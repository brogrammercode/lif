"""Permission-checked immutable response snapshots with conditional refresh."""

import hashlib
import os
import re
import shutil
from datetime import date, datetime, timezone

from boundary_policy import SourceBlocked
from source_policy import authorize
from storage import (InvalidData, atomic_json, local_path, read_json, safe_id, staged_directory,
                     manifest_file, verify_directory, ward_lock, write_json)
from ward_state import fingerprint


PAYLOAD = "payload.bin"
MANIFEST = "manifest.json"


def snapshot_root(root, source, field, key):
    return local_path(root / "sources" / "downloads" / safe_id(source) / safe_id(field) / safe_id(key))


def recover_staging(folder):
    for path in folder.glob(".pending-*"):
        if re.fullmatch(r"\.pending-[a-f0-9]{32}", path.name) and local_path(path).is_dir():
            names = {item.name for item in path.iterdir()}
            if names <= {PAYLOAD, MANIFEST}:
                for name in names:
                    local_path(path / name).unlink()
                path.rmdir()


def purge(folder, config, source, field, *, today):
    removed = []
    for target in folder.iterdir():
        if not re.fullmatch(r"[a-f0-9]{64}", target.name) or not local_path(target).is_dir():
            continue
        metadata = read_json(target / MANIFEST)
        if (metadata.get("kind") != "source-download" or metadata.get("revision") != target.name
                or metadata.get("source_id") != source or metadata.get("field") != field):
            raise InvalidData("Download manifest does not match its source scope.")
        try:
            policy = authorize(source, field, "retain", config=config, purpose="expiring", today=today)
            retain = policy["revision"] == metadata["policy_revision"] and today <= date.fromisoformat(metadata["expires_on"])
        except SourceBlocked:
            retain = False
        if not retain:
            payload = local_path(target / PAYLOAD)
            payload.unlink(missing_ok=True)
            removed.append(target.name)
    return removed


def expire(root, config, source, field, key):
    folder = snapshot_root(root, source, field, key)
    if not folder.is_dir():
        return {"outcome": "NO_SCOPED_DOWNLOADS", "expired_or_revoked": 0, "network_attempted": False}
    with ward_lock(folder / ".snapshot.lock"):
        removed = purge(folder, config, source, field, today=datetime.now(timezone.utc).date())
    return {"outcome": "EXPIRY_CHECKED", "expired_or_revoked": len(removed), "network_attempted": False}


def snapshot(client, root, source, field, key, suffix, parameters, *, schema, validate,
             capacity=64 * 1024 * 1024, disk_floor=16 * 1024 * 1024):
    folder = snapshot_root(root, source, field, key)
    today = datetime.now(timezone.utc).date()
    with ward_lock(folder / ".snapshot.lock"):
        recover_staging(folder)
        removed = purge(folder, client.config, source, field, today=today)
        policy = authorize(source, field, "retain", config=client.config, purpose="expiring", today=today)
        pointer = folder / "current.json"
        request = fingerprint({"suffix": suffix, "parameters": parameters})
        previous = None
        if pointer.exists() and (revision := safe_id(read_json(pointer)["revision"])) not in removed:
            target = folder / revision
            previous = verify_directory(target, {PAYLOAD: None}, "source-download")
            if previous["request_sha256"] != request or previous["schema_fingerprint"] != schema:
                raise InvalidData("Download request or schema changed for this key.")
        content, validator = client.fetch(source, field, suffix, parameters, purpose="expiring",
                                          etag=previous.get("etag") if previous else None)
        if content is None:
            if previous is None:
                raise InvalidData("Conditional source response lacks a valid local snapshot.")
            return {"outcome": "NOT_MODIFIED", "revision": previous["revision"]}
        validate(content)
        authorize(source, field, "retain", config=client.config, purpose="expiring")
        if validator and not re.fullmatch(r'(?:W/)?"[\x21\x23-\x7e]{0,250}"', validator):
            validator = None
        evidence = {"source_id": source, "field": field, "sha256": hashlib.sha256(content).hexdigest(),
                    "request_sha256": request, "schema_fingerprint": schema, "etag": validator,
                    "policy_revision": policy["revision"], "expires_on": policy["expires_on"],
                    "attribution": policy["attribution"]}
        revision = fingerprint(evidence)
        target = folder / revision
        if not target.exists():
            used = sum(local_path(path).stat().st_size for path in folder.glob(f"*/{PAYLOAD}"))
            if used + len(content) > capacity or shutil.disk_usage(folder).free < disk_floor + len(content):
                raise SourceBlocked("Managed download capacity is exhausted.")
            with staged_directory(target) as stage:
                with (stage / PAYLOAD).open("xb") as stream:
                    stream.write(content)
                    stream.flush()
                    os.fsync(stream.fileno())
                write_json(stage / MANIFEST, {**evidence, "kind": "source-download", "schema": 1,
                           "revision": revision, "retrieved_at": datetime.now(timezone.utc).isoformat(),
                           "files": {PAYLOAD: manifest_file(stage / PAYLOAD)}})
        stored = verify_directory(target, {PAYLOAD: None}, "source-download")
        if any(stored.get(key) != value for key, value in evidence.items()):
            raise InvalidData("Saved download differs from the approved evidence.")
        atomic_json(pointer, {"revision": revision})
        return {"outcome": "SNAPSHOT_SAVED", "revision": revision, "sha256": evidence["sha256"]}


def replay(root, config, source, field, key, *, purpose="canonical", export=True):
    folder = snapshot_root(root, source, field, key)
    with ward_lock(folder / ".snapshot.lock"):
        today = datetime.now(timezone.utc).date()
        removed = purge(folder, config, source, field, today=today)
        authorize(source, field, "process", config=config, purpose=purpose, today=today)
        if export:
            authorize(source, field, "export", config=config, purpose=purpose, today=today)
        revision = safe_id(read_json(folder / "current.json")["revision"])
        if revision in removed:
            raise SourceBlocked("Download snapshot expired.")
        target = folder / revision
        verify_directory(target, {PAYLOAD: None}, "source-download")
        return local_path(target / PAYLOAD).read_bytes()
