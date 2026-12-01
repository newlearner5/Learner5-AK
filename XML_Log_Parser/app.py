from __future__ import annotations

import re
from pathlib import Path

import streamlit as st

from exports import to_excel, to_tsv
from results_store import save_latest_results
from xml_parser import (
    CATEGORIES,
    XMLInputError,
    extract_line_items,
    parse_xml,
    repair_xml,
)


MAX_FILE_SIZE = 10 * 1024 * 1024
TABLE_COLUMNS = {
    "category": "Category",
    "extracted_text": "Extracted text",
}
LINE_ITEM_COLUMNS = {
    "line_id": "Line ID",
    "gross_amount": "Gross Amount",
    "ship_to": "Ship To",
    "ship_from": "Ship From",
    "tax_rate": "Tax Rate",
    "tax_amount": "Tax Amount",
    "tax_type": "Tax Type",
    "effective_tax_rate": "Effective Tax Rate",
    "vendor_registration": "Vendor Registration",
    "buyer_registration": "Buyer Registration",
    "tax_code": "Tax Code",
    "tax_rate_code": "Tax Rate Code",
}


def _format_field_name(field: str) -> str:
    spaced_field = re.sub(r"[_-]+", " ", field)
    spaced_field = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", spaced_field)
    spaced_field = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", spaced_field)
    acronyms = {
        "ein": "EIN",
        "gst": "GST",
        "gstin": "GSTIN",
        "id": "ID",
        "iso": "ISO",
        "pan": "PAN",
        "tin": "TIN",
        "uin": "UIN",
        "vat": "VAT",
    }
    return " ".join(
        acronyms.get(word.lower(), word.capitalize())
        for word in spaced_field.split()
    )


def display_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    grouped = {category: [] for category in CATEGORIES}
    for row in rows:
        grouped[row["category"]].append(row)

    visible_rows = []
    for category in CATEGORIES:
        category_rows = grouped[category]
        if category_rows:
            for row in category_rows:
                visible_rows.append(
                    {
                        "category": category,
                        "extracted_text": (
                            f"{_format_field_name(row['field'])}: {row['value']}"
                        ),
                    }
                )
        else:
            visible_rows.append(
                {"category": category, "extracted_text": ""}
            )
    return visible_rows


def display_line_items(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    return [
        {label: row[field] for field, label in LINE_ITEM_COLUMNS.items()}
        for row in rows
    ]


def main() -> None:
    st.set_page_config(page_title="XML Log Parser", page_icon="📄", layout="wide")
    st.title("XML Log Parser")
    st.write(
        "Upload an XML log to extract company, registration, address, error, tax, "
        "and jurisdiction details."
    )
    st.caption(
        "Extraction is based on XML tag and attribute names. Source labels are "
        "preserved; unrecognized or missing fields are not inferred."
    )

    uploaded_file = st.file_uploader(
        "Choose an XML log file",
        type=["xml"],
        help="Maximum file size: 10 MB.",
    )
    if uploaded_file is None:
        st.info("Upload an XML file to view and export the extracted table.")
        return

    xml_bytes = uploaded_file.getvalue()
    if len(xml_bytes) > MAX_FILE_SIZE:
        st.error("The XML file exceeds the 10 MB size limit.")
        return

    try:
        repaired_xml, repair_message = repair_xml(xml_bytes)
        line_item_rows = extract_line_items(xml_bytes)
        if line_item_rows:
            rows = [dict(row) for row in line_item_rows]
            visible_rows = display_line_items(rows)
            missing_categories = []
            result_type = "line_items"
        else:
            rows = parse_xml(xml_bytes)
            visible_rows = display_rows(rows)
            missing_categories = [
                category for category in CATEGORIES
                if not any(row["category"] == category for row in rows)
            ]
            result_type = "categorized_fields"
    except XMLInputError as exc:
        st.error(str(exc))
        return

    was_repaired = repair_message is not None
    if result_type == "categorized_fields":
        table_rows = [
            {TABLE_COLUMNS[key]: row[key] for key in TABLE_COLUMNS}
            for row in visible_rows
        ]
    else:
        table_rows = visible_rows

    try:
        save_latest_results(
            uploaded_file.name,
            rows,
            missing_categories,
            result_type=result_type,
        )
    except OSError as exc:
        st.error(f"Could not save the results file: {exc}")
        return

    if result_type == "line_items":
        line_count = len({row["line_id"] for row in rows if row["line_id"]})
        st.success(
            f"Extracted {len(rows)} tax detail row(s) across "
            f"{line_count} line item(s) from {Path(uploaded_file.name).name}."
        )
    elif rows:
        st.success(f"Extracted {len(rows)} field(s) from {Path(uploaded_file.name).name}.")
    else:
        st.warning("No fields matched the supported tag and attribute names.")

    if was_repaired:
        st.info(f"Automatic XML repair applied: {repair_message}")
    else:
        st.info("The uploaded file is already well-formed XML; no repair was needed.")

    st.subheader(
        "Line-item tax details" if result_type == "line_items" else "Parsed details"
    )
    st.table(table_rows)

    if result_type == "line_items":
        st.caption(
            "Each row represents one line-item tax component. Diagnostic message "
            "codes are omitted; registration fields are shown only when explicit "
            "registration values are present."
        )
    else:
        st.caption(
            "The table shows extracted text rather than XML paths. Full source paths "
            "are retained in `results/latest_results.json`."
        )
    xml_file_name = Path(uploaded_file.name).name
    xml_stem = Path(xml_file_name).stem or "xml_log"
    xml_download_name = (
        f"{xml_stem}_fixed.xml" if was_repaired else xml_file_name
    )
    xml_download_label = (
        "Download fixed XML" if was_repaired else "Download XML (unchanged)"
    )
    xml_download, excel_download, tsv_download = st.columns(3)
    xml_download.download_button(
        xml_download_label,
        data=repaired_xml,
        file_name=xml_download_name,
        mime="application/xml",
        width="stretch",
    )
    excel_download.download_button(
        "Download Excel workbook",
        data=to_excel(visible_rows),
        file_name="xml_log_results.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch",
    )
    tsv_download.download_button(
        "Download plain-text table (TSV)",
        data=to_tsv(visible_rows),
        file_name="xml_log_results.tsv",
        mime="text/tab-separated-values",
        width="stretch",
    )


if __name__ == "__main__":
    main()
