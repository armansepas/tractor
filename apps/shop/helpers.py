"""Shared helpers for Excel API harvesting: HTTP fetch, slugify, workbook I/O."""

import time
import re
from typing import Any

import openpyxl
import requests

EXCEL_PATH = "data/yadak-shop-product-cat-attrib.xlsx"
REQUEST_DELAY = 1.0


def loadWorkBook(path: str = EXCEL_PATH) -> openpyxl.Workbook:
    """Load an Excel workbook, preserving all sheets and formatting."""
    return openpyxl.load_workbook(path)


def saveWorkBook(wb: openpyxl.Workbook, path: str = EXCEL_PATH) -> None:
    """Save workbook to disk (called after each major change)."""
    wb.save(path)


def fetchJson(url: str, delay: float = REQUEST_DELAY) -> dict[str, Any]:
    """GET a URL and return parsed JSON. Sleeps *delay* seconds first to be polite."""
    time.sleep(delay)
    headers = {"User-Agent": "Mozilla/5.0 (compatible; YadakHarvest/1.0)"}
    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    return resp.json()


def slugify(text: str) -> str:
    """Clean up a text field for use as a code/identifier.

    Replaces whitespace and multiple hyphens with single hyphens,
    strips leading/trailing hyphens, and lowercases.  Keeps original
    characters (including Persian) — no transliteration.

    e.g. "نوع روغن موتور"  ->  "نوع-روغن-موتور"
         "  Some Text  "    ->  "some-text"
    """
    if not text or not str(text).strip():
        return ""
    text = str(text).strip()
    text = re.sub(r"[\s_]+", "-", text)
    text = re.sub(r"-+", "-", text)
    text = text.strip("-")
    return text.lower()


def findColumnIndex(ws: openpyxl.worksheet.worksheet.Worksheet, headerName: str) -> int | None:
    """Return 1-based column index for *headerName* in row 1, or None."""
    for cell in ws[1]:
        if cell.value == headerName:
            return cell.column
    return None


def rowIsPopulated(ws: openpyxl.worksheet.worksheet.Worksheet, rowIndex: int, colIndex: int) -> bool:
    """True if the cell at (rowIndex, colIndex) has a truthy value."""
    cell = ws.cell(row=rowIndex, column=colIndex)
    return cell.value is not None and str(cell.value).strip() != ""


def appendRow(ws: openpyxl.worksheet.worksheet.Worksheet, values: dict[int, Any]) -> int:
    """Append a dict of {column_index: value} as a new row; return new row number."""
    newRow = ws.max_row + 1
    for colIdx, val in values.items():
        ws.cell(row=newRow, column=colIdx, value=val)
    return newRow


def collectExisting(ws: openpyxl.worksheet.worksheet.Worksheet, colIndices: list[int]) -> set[tuple]:
    """Return a set of tuples for the given columns across all data rows (row >= 2)."""
    seen = set()
    for row in ws.iter_rows(min_row=2, values_only=False):
        key = tuple(row[i - 1].value for i in colIndices)
        if any(v is not None for v in key):
            seen.add(key)
    return seen


def delayBetweenRequests(seconds: float = REQUEST_DELAY) -> None:
    """Polite sleep between API calls."""
    time.sleep(seconds)
