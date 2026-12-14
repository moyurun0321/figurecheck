"""Fail before expanding untrusted input into a large in-memory table or image."""
from __future__ import annotations

import csv
from io import BytesIO, TextIOWrapper
from threading import Lock
import re
from xml.parsers import expat
from zipfile import BadZipFile, ZipFile

from PIL import Image, UnidentifiedImageError

MAX_CELLS = 2_000_000
MAX_ROWS = 500_000
MAX_COLUMNS = 512
MAX_WORKBOOK_BYTES = 80 * 1024 * 1024
MAX_PIXELS = 16_000_000
# Share the same critical section across inline previews, print views and downloads.
RENDER_LOCK = Lock()


def dimensions(rows, columns):
    if columns > MAX_COLUMNS or rows > MAX_ROWS or rows * columns > MAX_CELLS:
        raise ValueError("This table is too large to open safely. Split it into smaller files "
                         f"with at most {MAX_COLUMNS} columns, {MAX_ROWS:,} rows and {MAX_CELLS:,} cells.")


def check_delimited(payload, separator):
    for encoding in ("utf-8-sig", "cp932"):
        try:
            with TextIOWrapper(BytesIO(payload), encoding=encoding, newline="") as stream:
                rows = columns = 0
                for fields in csv.reader(stream, delimiter=separator):
                    if not fields:
                        continue
                    if not rows and any(len(s) > 512 for s in fields):
                        raise ValueError("Use short column headings (up to 512 characters).")
                    rows += 1
                    columns = max(columns, len(fields))
                    dimensions(rows, columns)
            return
        except UnicodeDecodeError:
            if encoding == "cp932":
                raise ValueError("Save the table as a UTF-8 CSV or TSV file.") from None
        except csv.Error:
            raise ValueError("Check the text and length of the cells in your file.") from None


def _forbid_doctype(*_):
    raise ValueError("This workbook contains unsupported XML. Save a new XLSX or CSV file.")


def _check_part(stream, sheet):
    # Dimensions declared by Excel can be missing, stale or much smaller than actual cells.
    rows = width = column = 0

    def start(name, attrs):
        nonlocal rows, width, column
        tag = name.rsplit(":", 1)[-1]
        if tag == "row":
            index = attrs.get("r", "")
            if index and not re.fullmatch(r"[0-9]{1,8}", index):
                raise ValueError("Invalid worksheet row number.")
            rows = max(rows + 1, int(index or "0"))
            column = 0
            dimensions(rows, width)
        elif tag == "c":
            ref = attrs.get("r")
            if ref:
                address = re.fullmatch(r"([A-Za-z]{1,3})[0-9]{1,8}", ref)
                if not address:
                    raise ValueError("Invalid worksheet cell reference.")
                column = 0
                for letter in address[1].upper():
                    column = column * 26 + ord(letter) - 64
            else:
                column += 1
            if column > width:
                width = column
                dimensions(rows, width)

    parser = expat.ParserCreate()
    parser.StartDoctypeDeclHandler = _forbid_doctype
    if sheet:
        parser.StartElementHandler = start
    parser.ParseFile(stream)
    return rows * width


def check_workbook(payload):
    try:
        with ZipFile(BytesIO(payload)) as book:
            entries = book.infolist()
            if len(entries) > 2048 or sum(entry.file_size for entry in entries) > MAX_WORKBOOK_BYTES:
                raise ValueError("This Excel workbook expands beyond the safe file limit. Use fewer sheets or a CSV.")
            cells = sheet_count = 0
            if len({entry.filename for entry in entries}) != len(entries):
                raise ValueError("This workbook has repeated files. Save a new XLSX and try again.")
            for entry in entries:
                name = entry.filename.lower()
                if entry.flag_bits & 1:
                    raise ValueError("Choose an unencrypted workbook.")
                if not name.endswith((".xml", ".rels")):
                    continue
                sheet = name.startswith("xl/worksheets/") and name.endswith(".xml")
                with book.open(entry) as stream:
                    cells += _check_part(stream, sheet)
                sheet_count += int(sheet)
                if cells > MAX_CELLS or sheet_count > 128:
                    raise ValueError("Use at most 128 sheets and 2,000,000 cells. No sheets were imported.")
    except (BadZipFile, expat.ExpatError, OSError, NotImplementedError, LookupError) as exc:
        raise ValueError("That workbook could not be read. Save a new XLSX or CSV file.") from exc


def reference_png(payload):
    try:
        with Image.open(BytesIO(payload), formats=["PNG"]) as image:
            if image.width * image.height > MAX_PIXELS or image.is_animated:
                raise ValueError("Choose a still PNG no larger than 16 megapixels.")
            image.verify()
    except (Image.DecompressionBombError, UnidentifiedImageError, OSError, SyntaxError, OverflowError) as exc:
        raise ValueError("Choose a valid PNG image for your reference.") from exc
