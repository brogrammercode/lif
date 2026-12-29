"""Bounded optional Poppler and multilingual Tesseract document operations."""

import csv
import io
import re
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

from boundary_policy import SourceBlocked
from storage import InvalidData


PDF_LIMIT = 4 * 1024 * 1024
PAGE_LIMIT = 8
OCR_LANGUAGES = {"eng", "hin", "eng+hin"}


def command(name, arguments, deadline):
    executable = shutil.which(name)
    if not executable:
        raise SourceBlocked(f"Local {name} tool is unavailable.")
    remaining = deadline - monotonic()
    if remaining <= 0:
        raise SourceBlocked("Document processing exceeded its local time budget.")
    try:
        result = subprocess.run([executable, *map(str, arguments)], capture_output=True,
                                timeout=remaining, creationflags=subprocess.CREATE_NO_WINDOW)
    except subprocess.TimeoutExpired as error:
        raise SourceBlocked("Document processing exceeded its local time budget.") from error
    if result.returncode:
        raise InvalidData("Local document tool rejected the input.")
    if len(result.stdout) > 2 * 1024 * 1024:
        raise InvalidData("Document tool exceeded its output limit.")
    return result.stdout


def ocr_tokens(payload):
    reader = csv.DictReader(io.StringIO(payload.decode("utf-8")), delimiter="\t")
    expected = {"page_num", "block_num", "par_num", "line_num", "word_num", "conf", "text", "level"}
    if not reader.fieldnames or not expected <= set(reader.fieldnames):
        raise InvalidData("OCR output has an invalid token schema.")
    lines = defaultdict(list)
    for row in reader:
        if row.get("level") != "5" or not row.get("text", "").strip():
            continue
        confidence = float(row["conf"])
        if not 0 <= confidence <= 100:
            raise InvalidData("OCR word has invalid confidence.")
        key = tuple(int(row[field]) for field in ("page_num", "block_num", "par_num", "line_num"))
        lines[key].append({"text": row["text"].strip(), "confidence": round(confidence, 1),
                           "uncertain": confidence < 80 or any(character.isdecimal() for character in row["text"])})
    return [{"line": list(key), "tokens": tokens} for key, tokens in sorted(lines.items())]


def pdf_pages(payload, *, ocr=None):
    if len(payload) > PDF_LIMIT or not payload.startswith(b"%PDF-"):
        raise InvalidData("PDF has an unsupported header or size.")
    if ocr is not None and ocr not in OCR_LANGUAGES:
        raise InvalidData("Choose eng, hin or eng+hin for OCR.")
    if ocr and not shutil.which("tesseract"):
        raise SourceBlocked("Local OCR engine or its requested language is unavailable.")
    deadline = monotonic() + 40
    with TemporaryDirectory(prefix="onegeo-pdf-") as folder:
        source = Path(folder) / "document.pdf"
        source.write_bytes(payload)
        info = command("pdfinfo", [source], deadline).decode("utf-8", errors="replace")
        pages = re.search(r"(?im)^Pages:\s+(\d+)\s*$", info)
        if (not pages or not 1 <= int(pages[1]) <= PAGE_LIMIT
                or re.search(r"(?im)^Encrypted:\s+yes", info)):
            raise InvalidData("PDF is encrypted, lacks a page count or exceeds the page limit.")
        if not ocr:
            content = command("pdftotext", ["-layout", "-enc", "UTF-8", source, "-"], deadline)
            split = content.decode("utf-8").split("\f")
            if split[-1] == "":
                split.pop()
            if len(split) != int(pages[1]):
                raise InvalidData("PDF text extraction did not reconcile the page count.")
            if not any(page.strip() for page in split):
                raise SourceBlocked("Scanned PDF requires explicitly enabled local OCR.")
            return split
        installed = set(command("tesseract", ["--list-langs"], deadline).decode("utf-8").splitlines())
        if not set(ocr.split("+")) <= installed:
            raise SourceBlocked("Local OCR engine or its requested language is unavailable.")
        prefix = Path(folder) / "render"
        command("pdftoppm", ["-f", 1, "-l", pages[1], "-scale-to", 1800, "-png", source, prefix], deadline)
        images = sorted(Path(folder).glob("render-*.png"))
        if len(images) != int(pages[1]):
            raise InvalidData("Local renderer did not produce all approved OCR pages.")
        return [ocr_tokens(command("tesseract", [image, "stdout", "-l", ocr, "tsv"], deadline)) for image in images]
