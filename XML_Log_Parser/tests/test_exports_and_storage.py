import csv
import json
import tempfile
import unittest
from pathlib import Path
from io import BytesIO, StringIO

from openpyxl import load_workbook

from exports import to_excel, to_tsv
from results_store import save_latest_results


class ExportAndStorageTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {
                "category": "Company details",
                "extracted_text": '=HYPERLINK("https://example.invalid")',
            }
        ]

    def test_tsv_contains_table_headers_and_values(self):
        output = to_tsv(self.rows)
        table = list(csv.reader(StringIO(output), delimiter="\t"))

        self.assertEqual(
            table[0],
            ["Category", "Extracted text"],
        )
        self.assertEqual(table[1][1], self.rows[0]["extracted_text"])

    def test_excel_cells_are_stored_as_text(self):
        workbook_bytes = to_excel(self.rows)
        workbook = load_workbook(BytesIO(workbook_bytes), data_only=False)
        cell = workbook["XML Results"]["B2"]

        self.assertEqual(cell.value, self.rows[0]["extracted_text"])
        self.assertEqual(cell.data_type, "s")
        self.assertEqual(workbook["XML Results"].freeze_panes, "A2")
        workbook.close()

    def test_line_item_exports_keep_the_line_item_columns(self):
        rows = [
            {
                "Line ID": "001",
                "Gross Amount": "100.00",
                "Tax Amount": "4.00",
                "Tax Code": "ERP-1",
            }
        ]

        table = list(csv.reader(StringIO(to_tsv(rows)), delimiter="\t"))
        workbook = load_workbook(BytesIO(to_excel(rows)), data_only=False)
        worksheet = workbook["XML Results"]

        self.assertEqual(
            table,
            [
                ["Line ID", "Gross Amount", "Tax Amount", "Tax Code"],
                ["001", "100.00", "4.00", "ERP-1"],
            ],
        )
        self.assertEqual(
            [worksheet.cell(1, column).value for column in range(1, 5)],
            ["Line ID", "Gross Amount", "Tax Amount", "Tax Code"],
        )
        self.assertEqual(worksheet["C2"].value, "4.00")
        self.assertEqual(worksheet["C2"].data_type, "s")
        workbook.close()

    def test_latest_results_file_is_written_as_json(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            destination = Path(temporary_directory) / "results" / "latest.json"
            save_latest_results(
                "log.xml",
                self.rows,
                ["Registration details"],
                destination=destination,
                result_type="categorized_fields",
            )

            payload = json.loads(destination.read_text(encoding="utf-8"))
            self.assertEqual(payload["source_file"], "log.xml")
            self.assertEqual(payload["result_type"], "categorized_fields")
            self.assertEqual(payload["rows"], self.rows)
            self.assertEqual(payload["missing_categories"], ["Registration details"])
            self.assertIsNotNone(payload["processed_at"])


if __name__ == "__main__":
    unittest.main()
