import unittest

from app import display_line_items, display_rows


class DisplayRowsTests(unittest.TestCase):
    def test_formats_extracted_values_as_plain_text_without_xml_paths(self):
        rows = display_rows(
            [
                {
                    "category": "Tax rates applied",
                    "field": "GSTTaxRate",
                    "source": "Taxes/GSTTaxRate",
                    "value": "0.09",
                }
            ]
        )

        tax_row = next(
            row for row in rows if row["category"] == "Tax rates applied"
        )
        self.assertEqual(
            tax_row,
            {
                "category": "Tax rates applied",
                "extracted_text": "GST Tax Rate: 0.09",
            },
        )
        self.assertNotIn("source", tax_row)
        self.assertEqual(
            next(row for row in rows if row["category"] == "Error codes")[
                "extracted_text"
            ],
            "",
        )

    def test_displays_line_item_tax_fields_without_diagnostic_codes(self):
        rows = display_line_items(
            [
                {
                    "line_id": "001",
                    "gross_amount": "100.00",
                    "ship_to": "City: Mumbai",
                    "ship_from": "City: Pune",
                    "tax_rate": "0.04",
                    "tax_amount": "4.00",
                    "tax_type": "STATE",
                    "effective_tax_rate": "0.06",
                    "vendor_registration": "",
                    "buyer_registration": "",
                    "tax_code": "ERP-1",
                    "tax_rate_code": "TX1",
                }
            ]
        )

        self.assertEqual(
            rows[0],
            {
                "Line ID": "001",
                "Gross Amount": "100.00",
                "Ship To": "City: Mumbai",
                "Ship From": "City: Pune",
                "Tax Rate": "0.04",
                "Tax Amount": "4.00",
                "Tax Type": "STATE",
                "Effective Tax Rate": "0.06",
                "Vendor Registration": "",
                "Buyer Registration": "",
                "Tax Code": "ERP-1",
                "Tax Rate Code": "TX1",
            },
        )
        self.assertNotIn("Error Code", rows[0])


if __name__ == "__main__":
    unittest.main()
