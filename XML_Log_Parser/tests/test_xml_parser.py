import unittest
from xml.etree import ElementTree

from xml_parser import (
    CATEGORIES,
    XMLInputError,
    extract_line_items,
    parse_xml,
    repair_xml,
)


class ParseXMLTests(unittest.TestCase):
    def test_extracts_requested_fields_and_preserves_source_paths(self):
        xml = b"""\
        <Log>
          <CompanyDetails>
            <CompanyName>Northwind Retail</CompanyName>
            <GSTIN>27ABC123</GSTIN>
          </CompanyDetails>
          <Addresses>
            <ShipTo><City>Mumbai</City></ShipTo>
            <ShipFrom><City>Pune</City></ShipFrom>
          </Addresses>
          <Errors><Error><Code>E-102</Code></Error></Errors>
          <Taxes><TaxRate>18%</TaxRate><Jurisdiction>MH</Jurisdiction></Taxes>
        </Log>
        """

        rows = parse_xml(xml)
        values_by_category = {}
        for row in rows:
            values_by_category.setdefault(row["category"], []).append(row)

        self.assertEqual(
            [row["value"] for row in values_by_category["Company details"]],
            ["Northwind Retail", "27ABC123"],
        )
        self.assertEqual(
            [row["value"] for row in values_by_category["Registration details"]],
            ["27ABC123"],
        )
        self.assertEqual(
            [row["value"] for row in values_by_category["Address details - Ship to"]],
            ["Mumbai"],
        )
        self.assertEqual(
            [row["value"] for row in values_by_category["Address details - Ship from"]],
            ["Pune"],
        )
        self.assertEqual(
            [row["value"] for row in values_by_category["Error codes"]],
            ["E-102"],
        )
        self.assertEqual(
            [row["value"] for row in values_by_category["Tax rates applied"]],
            ["18%"],
        )
        self.assertEqual(
            [row["value"] for row in values_by_category["Jurisdiction applied"]],
            ["MH"],
        )
        self.assertEqual(rows[0]["source"], "Log/CompanyDetails/CompanyName")

    def test_extracts_matching_attributes(self):
        rows = parse_xml(b'<Log><Company name="Example Co" /></Log>')

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["field"], "name")
        self.assertEqual(rows[0]["source"], "Log/Company/@name")
        self.assertEqual(rows[0]["value"], "Example Co")

    def test_namespaced_tags_are_matched_by_local_name(self):
        rows = parse_xml(
            b'<doc:Log xmlns:doc="urn:example"><doc:ShipTo>'
            b'<doc:City>Delhi</doc:City></doc:ShipTo></doc:Log>'
        )

        self.assertEqual(rows[0]["source"], "Log/ShipTo/City")
        self.assertEqual(rows[0]["category"], "Address details - Ship to")

    def test_extracts_concatenated_xml_records_and_origin_addresses(self):
        xml = (
            b"<PurchaseOrderRequest><Buyer><Company>DK001</Company>"
            b"<Destination><Country>SG</Country></Destination></Buyer>"
            b"</PurchaseOrderRequest>\n"
            b"<PurchaseOrderResponse><Vendor><PhysicalOrigin><Country>SG</Country>"
            b"</PhysicalOrigin></Vendor><Taxes><EffectiveRate>0.09</EffectiveRate>"
            b"<Jurisdiction>SINGAPORE</Jurisdiction></Taxes></PurchaseOrderResponse>"
        )

        rows = parse_xml(xml)
        values_by_category = {}
        for row in rows:
            values_by_category.setdefault(row["category"], []).append(row)

        self.assertEqual(
            [row["value"] for row in values_by_category["Company details"]],
            ["DK001"],
        )
        self.assertEqual(
            [row["value"] for row in values_by_category["Address details - Ship to"]],
            ["SG"],
        )
        self.assertEqual(
            [row["value"] for row in values_by_category["Address details - Ship from"]],
            ["SG"],
        )
        self.assertEqual(
            [row["value"] for row in values_by_category["Tax rates applied"]],
            ["0.09"],
        )
        self.assertEqual(
            [row["value"] for row in values_by_category["Jurisdiction applied"]],
            ["SINGAPORE"],
        )

    def test_repairs_concatenated_records_with_a_single_root(self):
        xml = b"<Request><Company>ACME</Company></Request>\n<Response><Code>OK</Code></Response>"

        repaired, repair_message = repair_xml(xml)
        root = ElementTree.fromstring(repaired)

        self.assertIn("XMLLogRecords", repair_message)
        self.assertEqual(root.tag, "XMLLogRecords")
        self.assertEqual(len(root), 2)
        repaired_rows = parse_xml(repaired)
        original_rows = parse_xml(xml)
        self.assertEqual(
            [
                (row["category"], row["field"], row["value"])
                for row in repaired_rows
            ],
            [
                (row["category"], row["field"], row["value"])
                for row in original_rows
            ],
        )
        self.assertTrue(repaired_rows[0]["source"].startswith("XMLLogRecords/"))

    def test_valid_single_document_is_returned_unchanged(self):
        xml = b"<Log><Company>ACME</Company></Log>"

        repaired, repair_message = repair_xml(xml)

        self.assertIsNone(repair_message)
        self.assertEqual(repaired, xml)

    def test_removes_known_browser_xml_notice(self):
        notice = (
            b"This XML file does not appear to have any style information associated with it. "
            b"The document tree is shown below.\n"
        )
        xml = notice + b"<Log><Company>ACME</Company></Log>"

        repaired, repair_message = repair_xml(xml)

        self.assertIn("browser's XML viewer", repair_message)
        self.assertEqual(repaired, b"<Log><Company>ACME</Company></Log>")
        self.assertEqual(parse_xml(xml)[0]["value"], "ACME")

    def test_extracts_osd_tax_calculation_fields(self):
        xml = b"""\
        <LOG>
          <taxCalculationResponse xmlns="urn:tax">
            <OUTDATA>
              <COMPANY_ID>272749</COMPANY_ID>
              <COMPANY_NAME>Example Company</COMPANY_NAME>
              <VENDOR_NAME>Example Vendor</VENDOR_NAME>
              <INVOICE>
                <MESSAGE><CODE>COMPANY_NAME_MISMATCH</CODE></MESSAGE>
                <SHIP_FROM><COUNTRY>US</COUNTRY></SHIP_FROM>
                <SHIP_TO><STATE>NY</STATE></SHIP_TO>
                <LINE>
                  <TAX>
                    <TAX_RATE>0.089</TAX_RATE>
                    <EFFECTIVE_TAX_RATE>0.0889</EFFECTIVE_TAX_RATE>
                    <JURISDICTION_TEXT>New York</JURISDICTION_TEXT>
                  </TAX>
                </LINE>
              </INVOICE>
            </OUTDATA>
          </taxCalculationResponse>
        </LOG>
        """

        rows = parse_xml(xml)
        values_by_category = {}
        for row in rows:
            values_by_category.setdefault(row["category"], []).append(row["value"])

        self.assertIn("Example Company", values_by_category["Company details"])
        self.assertIn("Example Vendor", values_by_category["Company details"])
        self.assertIn("272749", values_by_category["Registration details"])
        self.assertIn("US", values_by_category["Address details - Ship from"])
        self.assertIn("NY", values_by_category["Address details - Ship to"])
        self.assertIn("COMPANY_NAME_MISMATCH", values_by_category["Error codes"])
        self.assertIn("0.089", values_by_category["Tax rates applied"])
        self.assertIn("0.0889", values_by_category["Tax rates applied"])
        self.assertIn("New York", values_by_category["Jurisdiction applied"])

    def test_extracts_line_items_and_joins_request_shipping_by_line_id(self):
        xml = b"""\
        <LOG>
          <taxCalculationRequest>
            <INDATA><INVOICE>
              <VENDOR><TAX_REGISTRATION_NUMBER>V-REG-1</TAX_REGISTRATION_NUMBER></VENDOR>
              <BUYER><GSTIN>B-REG-1</GSTIN></BUYER>
              <LINE ID="001">
                <GROSS_AMOUNT>100.00</GROSS_AMOUNT>
                <SHIP_TO><CITY>Mumbai</CITY><COUNTRY>IN</COUNTRY></SHIP_TO>
                <SHIP_FROM><CITY>Pune</CITY><COUNTRY>IN</COUNTRY></SHIP_FROM>
              </LINE>
              <LINE ID="002">
                <GROSS_AMOUNT>200.00</GROSS_AMOUNT>
                <SHIP_TO><CITY>Delhi</CITY><COUNTRY>IN</COUNTRY></SHIP_TO>
                <SHIP_FROM><CITY>Jaipur</CITY><COUNTRY>IN</COUNTRY></SHIP_FROM>
              </LINE>
            </INVOICE></INDATA>
          </taxCalculationRequest>
          <taxCalculationResponse>
            <OUTDATA><INVOICE>
              <MESSAGE><CODE>DIAGNOSTIC_CODE</CODE></MESSAGE>
              <LINE ID="002">
                <GROSS_AMOUNT>200.00</GROSS_AMOUNT>
                <TAX_SUMMARY>
                  <EFFECTIVE_TAX_RATE>0.05</EFFECTIVE_TAX_RATE>
                  <ACCRUAL_AMOUNT><DOCUMENT_AMOUNT>10.00</DOCUMENT_AMOUNT></ACCRUAL_AMOUNT>
                </TAX_SUMMARY>
                <TAX>
                  <ERP_TAX_CODE>ERP-2</ERP_TAX_CODE>
                  <TAX_RATE_CODE>TX2</TAX_RATE_CODE>
                  <TAX_TYPE>STATE</TAX_TYPE>
                  <TAX_RATE>0.05</TAX_RATE>
                  <TAX_AMOUNT><DOCUMENT_AMOUNT>10.00</DOCUMENT_AMOUNT></TAX_AMOUNT>
                </TAX>
              </LINE>
              <LINE ID="001">
                <GROSS_AMOUNT>100.00</GROSS_AMOUNT>
                <TAX_SUMMARY><EFFECTIVE_TAX_RATE>0.06</EFFECTIVE_TAX_RATE></TAX_SUMMARY>
                <TAX>
                  <ERP_TAX_CODE>ERP-1</ERP_TAX_CODE>
                  <TAX_RATE_CODE>TX1</TAX_RATE_CODE>
                  <TAX_TYPE>STATE</TAX_TYPE>
                  <TAX_RATE>0.04</TAX_RATE>
                  <TAX_AMOUNT>
                    <DOCUMENT_AMOUNT>4.00</DOCUMENT_AMOUNT>
                    <AUTHORITY_AMOUNT>4.00</AUTHORITY_AMOUNT>
                  </TAX_AMOUNT>
                </TAX>
                <TAX>
                  <ERP_TAX_CODE>ERP-1</ERP_TAX_CODE>
                  <TAX_RATE_CODE>TX1-CITY</TAX_RATE_CODE>
                  <TAX_TYPE>CITY</TAX_TYPE>
                  <TAX_RATE>0.02</TAX_RATE>
                  <TAX_AMOUNT><DOCUMENT_AMOUNT>2.00</DOCUMENT_AMOUNT></TAX_AMOUNT>
                </TAX>
              </LINE>
            </INVOICE></OUTDATA>
          </taxCalculationResponse>
        </LOG>
        """

        rows = extract_line_items(xml)

        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["line_id"], "002")
        self.assertEqual(rows[0]["ship_to"], "City: Delhi; Country: IN")
        self.assertEqual(rows[0]["tax_amount"], "10.00")
        self.assertEqual(rows[0]["effective_tax_rate"], "0.05")
        self.assertEqual(rows[0]["vendor_registration"], "V-REG-1")
        self.assertEqual(rows[0]["buyer_registration"], "B-REG-1")
        self.assertEqual(rows[1]["line_id"], "001")
        self.assertEqual(rows[1]["ship_to"], "City: Mumbai; Country: IN")
        self.assertEqual(rows[1]["tax_code"], "ERP-1")
        self.assertEqual(rows[1]["tax_rate_code"], "TX1")
        self.assertEqual(rows[2]["tax_type"], "CITY")
        self.assertEqual(rows[2]["tax_amount"], "2.00")
        self.assertNotIn("error_code", rows[0])

    def test_rejects_malformed_and_unsafe_xml(self):
        with self.assertRaises(XMLInputError):
            parse_xml(b"<Log>")

        unsafe_xml = (
            b'<!DOCTYPE Log [<!ENTITY example "not allowed">]>'
            b"<Log>&example;</Log>"
        )
        with self.assertRaises(XMLInputError):
            parse_xml(unsafe_xml)

    def test_empty_xml_is_rejected(self):
        with self.assertRaises(XMLInputError):
            parse_xml(b"")


if __name__ == "__main__":
    unittest.main()
