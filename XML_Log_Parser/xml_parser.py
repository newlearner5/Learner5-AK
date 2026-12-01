from __future__ import annotations

from typing import TypedDict
from xml.etree import ElementTree

from defusedxml import ElementTree as SafeElementTree
from defusedxml.common import DefusedXmlException


CATEGORIES = (
    "Company details",
    "Registration details",
    "Address details - Ship to",
    "Address details - Ship from",
    "Error codes",
    "Tax rates applied",
    "Jurisdiction applied",
)

_COMPANY_MARKERS = (
    "company",
    "organization",
    "organisation",
    "business",
    "legalentity",
)
_COMPANY_ROLE_MARKERS = ("vendor", "seller", "buyer", "supplier", "customer")
_COMPANY_NAME_FIELDS = {
    "name",
    "companyname",
    "businessname",
    "legalname",
    "vendorname",
    "sellername",
    "buyername",
    "suppliername",
    "customername",
}
_REGISTRATION_MARKERS = (
    "registration",
    "regno",
    "regnumber",
    "regid",
    "gstin",
    "gstno",
    "vatid",
    "vatno",
    "taxid",
    "taxnumber",
    "taxno",
    "companyid",
)
_SHORT_REGISTRATION_MARKERS = {"ein", "pan", "tin", "uin"}
_XML_VIEWER_NOTICE = (
    b"This XML file does not appear to have any style information associated with it. "
    b"The document tree is shown below."
)
_SHIP_TO_MARKERS = (
    "shipto",
    "shippingto",
    "deliveryaddress",
    "destinationaddress",
    "destination",
    "consignee",
)
_SHIP_FROM_MARKERS = (
    "shipfrom",
    "shippingfrom",
    "dispatchfrom",
    "originaddress",
    "physicalorigin",
    "administrativeorigin",
    "origin",
    "senderaddress",
)


class ParsedRow(TypedDict):
    category: str
    field: str
    source: str
    value: str


class LineItemRow(TypedDict):
    line_id: str
    gross_amount: str
    ship_to: str
    ship_from: str
    tax_rate: str
    tax_amount: str
    tax_type: str
    effective_tax_rate: str
    vendor_registration: str
    buyer_registration: str
    tax_code: str
    tax_rate_code: str


class XMLInputError(ValueError):
    """Raised when an uploaded file is unsafe or is not well-formed XML."""


def _local_name(name: str) -> str:
    return name.rsplit("}", 1)[-1]


def _normalize(name: str) -> str:
    return "".join(character.lower() for character in _local_name(name) if character.isalnum())


def _address_category(path: list[str]) -> str | None:
    for part in reversed(path):
        normalized = _normalize(part)
        if any(marker in normalized for marker in _SHIP_TO_MARKERS):
            return "Address details - Ship to"
        if any(marker in normalized for marker in _SHIP_FROM_MARKERS):
            return "Address details - Ship from"
    return None


def _is_company_detail(normalized_path: list[str]) -> bool:
    if any(marker in part for part in normalized_path for marker in _COMPANY_MARKERS):
        return True
    if normalized_path[-1] in {"vendorname", "vendornumber"}:
        return True
    return normalized_path[-1] in _COMPANY_NAME_FIELDS and any(
        marker in part
        for part in normalized_path[:-1]
        for marker in _COMPANY_ROLE_MARKERS
    )


def _classify(path: list[str]) -> list[str]:
    normalized_path = [_normalize(part) for part in path]
    field_name = normalized_path[-1]
    joined_path = "".join(normalized_path)
    categories: set[str] = set()

    address_category = _address_category(path)
    if address_category:
        categories.add(address_category)

    if _is_company_detail(normalized_path):
        categories.add("Company details")

    if any(
        marker in part
        for part in normalized_path
        for marker in _REGISTRATION_MARKERS
    ) or any(part in _SHORT_REGISTRATION_MARKERS for part in normalized_path):
        categories.add("Registration details")

    has_error_context = any(
        marker in part
        for part in normalized_path
        for marker in ("error", "fault", "message", "responsecode")
    )
    if has_error_context and (
        "code" in field_name
        or field_name in {"id", "no", "number"}
    ):
        categories.add("Error codes")

    has_tax_context = any(
        part.startswith(("tax", "vat", "gst"))
        for part in normalized_path
    )
    has_rate_field = any(
        marker in part for part in normalized_path for marker in ("rate", "percent")
    )
    if has_tax_context and has_rate_field:
        categories.add("Tax rates applied")

    if "jurisdiction" in joined_path:
        categories.add("Jurisdiction applied")

    return [category for category in CATEGORIES if category in categories]


def _strip_xml_viewer_notice(xml_bytes: bytes) -> bytes:
    content = xml_bytes.lstrip(b"\xef\xbb\xbf \t\r\n")
    if content.startswith(_XML_VIEWER_NOTICE):
        return content[len(_XML_VIEWER_NOTICE) :].lstrip()
    return xml_bytes


def _parse_xml_root(
    xml_bytes: bytes,
) -> tuple[ElementTree.Element, bool, bytes, bool]:
    if not xml_bytes:
        raise XMLInputError("The uploaded XML file is empty.")

    cleaned_xml = _strip_xml_viewer_notice(xml_bytes)
    notice_removed = cleaned_xml != xml_bytes
    try:
        root = SafeElementTree.fromstring(cleaned_xml)
    except DefusedXmlException as exc:
        raise XMLInputError("The XML contains a prohibited DTD or entity declaration.") from exc
    except ElementTree.ParseError:
        try:
            root = SafeElementTree.fromstring(
                b"<XMLLogRecords>" + cleaned_xml + b"</XMLLogRecords>"
            )
        except DefusedXmlException as exc:
            raise XMLInputError(
                "The XML contains a prohibited DTD or entity declaration."
            ) from exc
        except ElementTree.ParseError as exc:
            raise XMLInputError(
                f"The file is not well-formed XML or a valid sequence of XML records: {exc}"
            ) from exc

        if root.text and root.text.strip():
            raise XMLInputError("Unexpected text appears outside the XML records.")
        if any(child.tail and child.tail.strip() for child in root):
            raise XMLInputError("Unexpected text appears outside the XML records.")
        fixed_xml = ElementTree.tostring(
            root,
            encoding="utf-8",
            xml_declaration=True,
        )
        return root, True, fixed_xml, True
    return root, False, cleaned_xml, notice_removed


def repair_xml(xml_bytes: bytes) -> tuple[bytes, str | None]:
    root, is_fragment_sequence, cleaned_xml, notice_removed = _parse_xml_root(xml_bytes)
    if is_fragment_sequence:
        return cleaned_xml, "Wrapped concatenated XML records in one XMLLogRecords root."
    if notice_removed:
        return cleaned_xml, "Removed the non-XML notice inserted by the browser's XML viewer."
    return xml_bytes, None


def _direct_child(
    element: ElementTree.Element | None,
    tag_name: str,
) -> ElementTree.Element | None:
    if element is None:
        return None
    normalized_tag = _normalize(tag_name)
    return next(
        (child for child in element if _normalize(child.tag) == normalized_tag),
        None,
    )


def _direct_children(element: ElementTree.Element | None, tag_name: str) -> list[ElementTree.Element]:
    if element is None:
        return []
    normalized_tag = _normalize(tag_name)
    return [
        child for child in element if _normalize(child.tag) == normalized_tag
    ]


def _direct_text(element: ElementTree.Element | None, tag_name: str) -> str:
    child = _direct_child(element, tag_name)
    return (child.text or "").strip() if child is not None else ""


def _first_descendant(
    element: ElementTree.Element,
    tag_name: str,
) -> ElementTree.Element | None:
    normalized_tag = _normalize(tag_name)
    return next(
        (
            candidate
            for candidate in element.iter()
            if _normalize(candidate.tag) == normalized_tag
        ),
        None,
    )


def _invoice_for(
    calculation: ElementTree.Element | None,
    data_tag: str,
) -> ElementTree.Element | None:
    data = _direct_child(calculation, data_tag)
    return _direct_child(data, "INVOICE")


def _line_identifier(line: ElementTree.Element | None) -> str:
    if line is None:
        return ""
    for name, value in line.attrib.items():
        if _normalize(name) == "id" and value.strip():
            return value.strip()
    for tag_name in ("LINE_ID", "LINE_NUMBER", "ID"):
        value = _direct_text(line, tag_name)
        if value:
            return value
    return ""


def _amount_text(element: ElementTree.Element | None, amount_tag: str) -> str:
    amount = _direct_child(element, amount_tag)
    if amount is None:
        return ""
    return (
        _direct_text(amount, "DOCUMENT_AMOUNT")
        or _direct_text(amount, "AUTHORITY_AMOUNT")
        or (amount.text or "").strip()
    )


def _address_text(element: ElementTree.Element | None) -> str:
    if element is None:
        return ""

    fields = []
    for child in element.iter():
        if child is element or len(child) > 0:
            continue
        value = (child.text or "").strip()
        if value:
            label = _local_name(child.tag).replace("_", " ").title()
            fields.append(f"{label}: {value}")
    return "; ".join(fields) or (element.text or "").strip()


_LINE_REGISTRATION_MARKERS = (
    "registration",
    "regno",
    "regnumber",
    "regid",
    "gstin",
    "gstno",
    "vatid",
    "vatno",
    "vatnumber",
    "taxid",
    "taxno",
    "taxnumber",
    "taxidentificationnumber",
    "ein",
    "pan",
    "tin",
    "uin",
)


def _is_registration_field(name: str) -> bool:
    normalized_name = _normalize(name)
    return any(marker in normalized_name for marker in _LINE_REGISTRATION_MARKERS)


def _party_registrations(
    root: ElementTree.Element,
    role_markers: tuple[str, ...],
) -> str:
    values: list[str] = []
    seen: set[str] = set()

    def add_value(value: str) -> None:
        cleaned_value = value.strip()
        if cleaned_value and cleaned_value not in seen:
            values.append(cleaned_value)
            seen.add(cleaned_value)

    def visit(element: ElementTree.Element, parent_path: list[str]) -> None:
        name = _local_name(element.tag)
        path = [*parent_path, _normalize(name)]
        has_party_context = any(
            marker in part for part in path for marker in role_markers
        )
        has_registration_context = any(_is_registration_field(part) for part in path)
        text = (element.text or "").strip()
        if (
            has_party_context
            and has_registration_context
            and (not list(element) or _is_registration_field(name))
        ):
            add_value(text)

        if has_party_context:
            for attribute_name, attribute_value in element.attrib.items():
                if _is_registration_field(attribute_name):
                    add_value(attribute_value)

        for child in element:
            visit(child, path)

    visit(root, [])
    return "; ".join(values)


def extract_line_items(xml_bytes: bytes) -> list[LineItemRow]:
    root, _, _, _ = _parse_xml_root(xml_bytes)
    request = _first_descendant(root, "taxCalculationRequest")
    response = _first_descendant(root, "taxCalculationResponse")
    request_invoice = _invoice_for(request, "INDATA")
    response_invoice = _invoice_for(response, "OUTDATA")

    request_lines = _direct_children(request_invoice, "LINE")
    response_lines = _direct_children(response_invoice, "LINE")
    if not request_lines and not response_lines:
        return []

    request_lines_by_id = {
        line_id: line
        for line in request_lines
        if (line_id := _line_identifier(line))
    }
    vendor_registration = _party_registrations(root, ("vendor", "seller", "supplier"))
    buyer_registration = _party_registrations(root, ("buyer", "customer"))
    primary_lines = response_lines or request_lines
    rows: list[LineItemRow] = []

    for index, result_line in enumerate(primary_lines):
        line_id = _line_identifier(result_line)
        request_line = request_lines_by_id.get(line_id)
        if request_line is None and not line_id and index < len(request_lines):
            request_line = request_lines[index]

        summary = _direct_child(result_line, "TAX_SUMMARY")
        taxes: list[ElementTree.Element | None] = (
            list(_direct_children(result_line, "TAX")) or [None]
        )
        for tax in taxes:
            tax_amount = _amount_text(tax, "TAX_AMOUNT")
            tax_rate = _direct_text(tax, "TAX_RATE") if tax is not None else ""
            if tax is None:
                tax_amount = _amount_text(summary, "ACCRUAL_AMOUNT")
                tax_rate = _direct_text(summary, "TAX_RATE")

            response_ship_to = _direct_child(result_line, "SHIP_TO")
            request_ship_to = _direct_child(request_line, "SHIP_TO")
            response_ship_from = _direct_child(result_line, "SHIP_FROM")
            request_ship_from = _direct_child(request_line, "SHIP_FROM")
            ship_to = (
                request_ship_to
                if request_ship_to is not None
                else response_ship_to
            )
            ship_from = (
                request_ship_from
                if request_ship_from is not None
                else response_ship_from
            )
            rows.append(
                {
                    "line_id": line_id or _line_identifier(request_line),
                    "gross_amount": (
                        _direct_text(result_line, "GROSS_AMOUNT")
                        or _direct_text(request_line, "GROSS_AMOUNT")
                    ),
                    "ship_to": _address_text(ship_to),
                    "ship_from": _address_text(ship_from),
                    "tax_rate": tax_rate,
                    "tax_amount": tax_amount,
                    "tax_type": _direct_text(tax, "TAX_TYPE") if tax is not None else "",
                    "effective_tax_rate": (
                        _direct_text(summary, "EFFECTIVE_TAX_RATE")
                        or (_direct_text(tax, "EFFECTIVE_TAX_RATE") if tax is not None else "")
                    ),
                    "vendor_registration": vendor_registration,
                    "buyer_registration": buyer_registration,
                    "tax_code": _direct_text(tax, "ERP_TAX_CODE") if tax is not None else "",
                    "tax_rate_code": _direct_text(tax, "TAX_RATE_CODE") if tax is not None else "",
                }
            )
    return rows


def parse_xml(xml_bytes: bytes) -> list[ParsedRow]:
    root, is_fragment_sequence, _, _ = _parse_xml_root(xml_bytes)

    rows: list[ParsedRow] = []
    seen: set[tuple[str, str, str]] = set()

    def add_values(path: list[str], source: str, field: str, value: str) -> None:
        cleaned_value = value.strip()
        if not cleaned_value:
            return
        for category in _classify(path):
            key = (category, source, cleaned_value)
            if key not in seen:
                rows.append(
                    {
                        "category": category,
                        "field": field,
                        "source": source,
                        "value": cleaned_value,
                    }
                )
                seen.add(key)

    def visit(element: ElementTree.Element, parent_path: list[str]) -> None:
        name = _local_name(element.tag)
        path = [*parent_path, name]
        source_path = "/".join(path)

        for attribute_name, attribute_value in element.attrib.items():
            local_attribute = _local_name(attribute_name)
            add_values(
                [*path, local_attribute],
                f"{source_path}/@{local_attribute}",
                local_attribute,
                attribute_value,
            )

        if element.text:
            add_values(path, source_path, name, element.text)

        for child in element:
            visit(child, path)

    if is_fragment_sequence:
        for child in root:
            visit(child, [])
    else:
        visit(root, [])
    return rows
