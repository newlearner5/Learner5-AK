from __future__ import annotations

import csv
import io
from collections.abc import Iterable, Mapping

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter


HEADERS = ("Category", "Extracted text")
_COLUMN_WIDTHS = {
    "Category": 30,
    "Extracted text": 100,
    "Line ID": 10,
    "Gross Amount": 16,
    "Ship To": 45,
    "Ship From": 45,
    "Tax Rate": 14,
    "Tax Amount": 16,
    "Tax Type": 14,
    "Effective Tax Rate": 20,
    "Vendor Registration": 24,
    "Buyer Registration": 24,
    "Tax Code": 40,
    "Tax Rate Code": 18,
}


def _headers(rows: list[Mapping[str, str]]) -> tuple[str, ...]:
    if not rows:
        return HEADERS
    keys = tuple(rows[0].keys())
    return HEADERS if keys == ("category", "extracted_text") else keys


def _value_for_header(row: Mapping[str, str], header: str) -> str:
    if header == "Category" and "category" in row:
        return row["category"]
    if header == "Extracted text" and "extracted_text" in row:
        return row["extracted_text"]
    return row.get(header, "")


def to_tsv(rows: Iterable[Mapping[str, str]]) -> str:
    records = list(rows)
    headers = _headers(records)
    output = io.StringIO(newline="")
    writer = csv.writer(output, delimiter="\t", lineterminator="\n")
    writer.writerow(headers)
    for row in records:
        writer.writerow(_value_for_header(row, header) for header in headers)
    return output.getvalue()


def to_excel(rows: Iterable[Mapping[str, str]]) -> bytes:
    records = list(rows)
    headers = _headers(records)
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "XML Results"
    worksheet.append(headers)

    for cell in worksheet[1]:
        cell.font = Font(bold=True)

    for row in records:
        values = [str(_value_for_header(row, header)) for header in headers]
        worksheet.append(values)
        for cell in worksheet[worksheet.max_row]:
            cell.data_type = "s"

    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions
    for index, header in enumerate(headers, start=1):
        worksheet.column_dimensions[get_column_letter(index)].width = (
            _COLUMN_WIDTHS.get(header, max(12, len(header) + 2))
        )

    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()
