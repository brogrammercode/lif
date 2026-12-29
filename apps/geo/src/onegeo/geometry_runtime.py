"""Verified local dependencies used only by geometry commands."""

import platform
import re
import stat
import subprocess
import sys
from pathlib import PurePosixPath
from urllib.request import HTTPRedirectHandler, build_opener
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from storage import Busy, InvalidData, digest, local_path, read_json, safe_id, staged_directory, ward_lock


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def wheel_members(archive):
    files = archive.infolist()
    if len(files) > 10_000 or sum(item.file_size for item in files) > 100 * 1024 * 1024:
        raise InvalidData("Geometry wheel exceeds the member or extracted size limit.")
    seen = set()
    for item in files:
        parts = item.filename.rstrip("/").split("/")
        key = item.filename.rstrip("/").casefold()
        if (PurePosixPath(item.filename).is_absolute() or key in seen
                or item.compress_type not in {ZIP_STORED, ZIP_DEFLATED}
                or stat.S_IFMT(item.external_attr >> 16) not in {0, stat.S_IFREG, stat.S_IFDIR}
                or any(not part or part in {".", ".."} or part.endswith((".", " "))
                       or re.search(r'[<>:"\\|?*\x00-\x1f]', part)
                       or re.fullmatch(r"CON|PRN|AUX|NUL|COM[0-9¹²³]|LPT[0-9¹²³]", part.split(".", 1)[0], re.I)
                       for part in parts)):
            raise InvalidData("Unsafe geometry wheel member.")
        seen.add(key)
    return files


def install_wheel(stage, wheel):
    from source_policy import https_url

    endpoint = https_url(wheel["url"])
    if (endpoint.hostname != "files.pythonhosted.org" or not endpoint.path.endswith(".whl")
            or not re.fullmatch(r"[a-f0-9]{64}", wheel["sha256"])):
        raise InvalidData("A wheel must pin its official HTTPS artifact and SHA-256.")
    safe_id(wheel["name"])
    wheel_file = stage / (wheel["name"] + ".whl")
    with build_opener(NoRedirect()).open(wheel["url"], timeout=25) as response, wheel_file.open("xb") as stream:
        remaining = 32 * 1024 * 1024
        while block := response.read(65536):
            remaining -= len(block)
            if remaining < 0:
                raise InvalidData("Geometry dependency exceeds the download limit.")
            stream.write(block)
    if digest(wheel_file) != wheel["sha256"]:
        raise InvalidData(f"Geometry dependency checksum failed: {wheel['name']}")
    with ZipFile(wheel_file) as archive:
        archive.extractall(stage, members=wheel_members(archive))
    wheel_file.unlink()


def enable_geometry(app, offline, progress):
    enable_wheels(app, "geometry", offline, progress)


def enable_wheels(app, group, offline, progress):
    lockfile = app / f"{group}.lock.json"
    lock = read_json(lockfile)
    runtime_abi = f"cp{sys.version_info.major}{sys.version_info.minor}-win_amd64"
    if sys.platform != "win32" or platform.machine().upper() != "AMD64" or lock["abi"] != runtime_abi:
        raise Busy(f"The pinned {group} wheels require {lock['abi']}.")
    target = local_path(app / ".runtime" / (group + "-" + digest(lockfile)[:20]))
    if not target.is_dir():
        if offline:
            raise Busy("Geometry dependencies are not available offline. Run a geometry command once online.")
        with ward_lock(target.parent / f".{group}-bootstrap.lock"):
            if not target.is_dir():
                progress(f"Preparing pinned {group} dependencies")
                with staged_directory(target) as stage:
                    for wheel in lock["wheels"]:
                        install_wheel(stage, wheel)
                    check = subprocess.run(
                        [sys.executable, "-I", "-c",
                         "import sys; sys.path.insert(0,sys.argv[1]); "
                         "from importlib import import_module, metadata; "
                         "[import_module(name) for name in sys.argv[2:]]; "
                         "print(*(metadata.version(name) for name in sys.argv[2:]))",
                         str(stage), *(wheel["name"] for wheel in lock["wheels"])],
                        capture_output=True, text=True,
                    )
                    expected = " ".join(wheel["version"] for wheel in lock["wheels"])
                    if check.returncode or check.stdout.strip() != expected:
                        raise InvalidData(f"Geometry dependency smoke check failed: {check.stderr.strip()}")
    sys.path.insert(0, str(target))
