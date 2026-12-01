# XML Log Parser

A local, single-page web application that reads an XML log and displays
recognized company, registration, address, tax, and jurisdiction data in a table.
OSD tax-calculation logs receive a line-item tax table.

## Features

- Upload XML files up to 10 MB.
- Parse XML with DTD and entity declarations prohibited.
- Accept either a single XML document or a sequence of concatenated XML records.
- Remove the known browser XML-viewer notice or wrap valid concatenated records
  in one root, then offer the repaired XML for download.
- For OSD tax-calculation logs, join request and response lines by line ID and
  show one row per tax component, including gross amount, ship-to/from
  addresses, tax rate and amount, tax type, effective rate, explicit vendor or
  buyer registrations, ERP tax code, and tax-rate code. Diagnostic message
  codes are excluded from this table.
- For other supported XML logs, match field names using normalized XML tag and
  attribute names and display plain-text values in the existing category table.
- Download the displayed table as an Excel `.xlsx` workbook or tab-separated
  `.tsv` file.
- Save the latest successful parse to `results/latest_results.json`. A new
  successful parse replaces the previous result.

The parser uses tag and attribute names rather than guessing values from
unstructured text. Tax amounts are taken from the tax component's
`TAX_AMOUNT/DOCUMENT_AMOUNT` value; effective tax rate is taken from the
line-level tax summary. Vendor and buyer registration values are populated only
when explicit registration fields appear under the corresponding party.
XML schemas vary; unrecognized fields are not inferred automatically.
Structural repair is limited to wrapping valid top-level XML records and
removing the known browser XML-viewer notice; malformed tags and prohibited
DTD/entity declarations are reported rather than silently rewritten. The latest
JSON results retain the source file name, result type, and extracted rows.

The repository does not include XML input logs. Upload a local XML file to use
the application.

## Run on Windows

From this folder in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL printed by Streamlit, normally `http://localhost:8501`.

## Run tests

```powershell
python -m unittest discover -s tests -v
```

## Results and privacy

The JSON results file is created after a successful parse. It contains extracted
values and the uploaded filename; it does not retain the original XML file.
`results/` and XML files are excluded from Git so uploaded log details are not
accidentally committed. Keep the project directory in a location suitable for
the sensitivity of your logs.
