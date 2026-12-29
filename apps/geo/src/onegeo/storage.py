"""Local file commits and integrity checks."""

import csv
import ctypes
import hashlib
import json
import os
import re
import shutil
import stat
from contextlib import contextmanager
from pathlib import Path
from time import sleep
from uuid import uuid4

import msvcrt


class InvalidData(ValueError):
    pass


class Busy(RuntimeError):
    pass


def managed_root(path):
    root = local_path(path)
    for key, value in os.environ.items():
        if key.casefold().startswith("onedrive") and value:
            synced = Path(os.path.abspath(value))
            if root == synced or synced in root.parents:
                raise InvalidData("Use a local managed root outside synchronized folders.")
    marker = ".onegeo-root"
    if any((parent / marker).exists() for parent in root.parents):
        raise InvalidData("Managed workspaces cannot overlap.")
    known = {"registry", "sources", "incoming", "work", "state", "output", "quarantine",
             "backups", "source_scratch", marker}
    if root.exists() and not (root / marker).exists():
        if any(item.name not in known or not item.is_dir() for item in root.iterdir()):
            raise InvalidData("Select an empty directory or an existing OneGeo workspace.")
        for directory, subdirs, files in os.walk(root, followlinks=False):
            if marker in files:
                raise InvalidData("Managed workspaces cannot overlap.")
            subdirs[:] = [name for name in subdirs if not (
                (Path(directory) / name).lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
            )]
    root.mkdir(parents=True, exist_ok=True)
    try:
        write_json(root / marker, {"workspace": "onegeo", "schema": 1})
    except FileExistsError:
        if read_json(root / marker) != {"workspace": "onegeo", "schema": 1}:
            raise InvalidData("Managed workspace marker is invalid.")
    for name in known - {marker}:
        local_path(root / name).mkdir(exist_ok=True)
    return root


def atomic_json(path, value):
    path = local_path(path)
    temporary = path.parent / f".replace-{uuid4().hex}.json"
    try:
        write_json(temporary, value)
        for attempt in range(4):
            try:
                os.replace(temporary, path)
                return
            except OSError as error:
                if getattr(error, "winerror", None) not in {5, 32, 33} or attempt == 3:
                    raise
                sleep(0.05 * (attempt + 1))
    finally:
        temporary.unlink(missing_ok=True)


def safe_id(value):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}", value):
        raise InvalidData(f"Invalid identifier: {value!r}")
    if value.upper() in {"CON", "PRN", "AUX", "NUL"} or re.fullmatch(
        r"(COM|LPT)[0-9]", value.upper()
    ):
        raise InvalidData(f"Reserved Windows identifier: {value!r}")
    return value


def local_path(path):
    path = Path(os.path.abspath(path))
    if str(path).startswith("\\\\") or ctypes.windll.kernel32.GetDriveTypeW(path.anchor) == 4:
        raise InvalidData("Use a local drive for managed files.")
    for part in (*reversed(path.parents), path):
        try:
            attrs = part.lstat().st_file_attributes
        except FileNotFoundError:
            continue
        if attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise InvalidData(f"Reparse points are unsupported: {part}")
    return path


def digest(path):
    with local_path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def copy_sync(source, target):
    with local_path(source).open("rb") as incoming, target.open("xb") as outgoing:
        shutil.copyfileobj(incoming, outgoing)
        outgoing.flush()
        os.fsync(outgoing.fileno())


def write_json(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def read_json(path):
    with local_path(path).open(encoding="utf-8") as stream:
        return json.load(stream)


def write_csv(path, fields, rows):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
        stream.flush()
        os.fsync(stream.fileno())


def read_csv(path, fields=None):
    path = local_path(path)
    if path.stat().st_size > 64 * 1024 * 1024:
        raise InvalidData(f"CSV exceeds the local read limit: {path.name}")
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        header = reader.fieldnames
        if not header or len(set(header)) != len(header) or (fields and list(fields) != header):
            raise InvalidData(f"Invalid CSV header in {path.name}")
        rows = list(reader)
        if any(None in row or None in row.values() for row in rows):
            raise InvalidData(f"Invalid CSV row width in {path.name}")
        return rows


@contextmanager
def ward_lock(path, owner=None):
    path = local_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as stream:
        stream.seek(0)
        try:
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as error:
            try:
                record = read_json(path.with_suffix(".owner.json"))
            except (OSError, ValueError):
                record = {"status": "CLAIMING"}
            raise Busy(f"Active coordinator in {path.parent}: {record}") from error
        try:
            if owner is not None:
                from datetime import datetime, timezone
                atomic_json(path.with_suffix(".owner.json"), {
                    "pid": os.getpid(), "started_at": datetime.now(timezone.utc).isoformat(),
                    "run_id": owner, "status": "ACTIVE",
                })
            yield
        finally:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


@contextmanager
def staged_directory(target):
    target = local_path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    stage = target.parent / f".pending-{uuid4().hex}"
    stage.mkdir()
    try:
        yield stage
        stage.rename(target)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def manifest_file(path, *, csv_file=False):
    record = {"bytes": path.stat().st_size, "sha256": digest(path)}
    if csv_file:
        record["rows"] = len(read_csv(path))
    return record


def verify_directory(directory, schemas, kind):
    directory = local_path(directory)
    manifest = read_json(directory / "manifest.json")
    if (
        not isinstance(manifest, dict)
        or manifest.get("schema") != 1
        or manifest.get("kind") != kind
        or not isinstance(manifest.get("files"), dict)
        or set(manifest["files"]) != set(schemas)
    ):
        raise InvalidData(f"Invalid {kind} manifest: {directory}")
    if {entry.name for entry in directory.iterdir()} != {*schemas, "manifest.json"}:
        raise InvalidData(f"Unexpected files in {kind}: {directory}")
    for name, schema in schemas.items():
        path = local_path(directory / name)
        if manifest["files"][name] != manifest_file(path, csv_file=schema is not None):
            raise InvalidData(f"File integrity check failed: {path}")
        if schema is not None:
            read_csv(path, schema)
    return manifest
