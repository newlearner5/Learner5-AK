# User Instructions

1. Start the application from the `XML_Log_Parser` folder:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   python -m streamlit run app.py
   ```

2. Open the local browser address printed in the terminal.
3. Select **Browse files** and upload an `.xml` log file no larger than 10 MB.
   You can try `examples/sample_log.xml` first.
4. Review the results table:
   - OSD tax-calculation logs show one row per line-item tax component. The
     table includes line ID, gross amount, ship-to/from address, tax rate,
     tax amount, tax type, effective tax rate, explicit vendor/buyer
     registrations, ERP tax code, and tax-rate code. Request and response
     details are paired using the line ID. Diagnostic message codes are
     omitted.
   - Other supported XML logs show extracted text grouped by company,
     registration, address, error, tax-rate, and jurisdiction categories.
5. Select **Download Excel workbook** to save the displayed table as an `.xlsx`
   file, or **Download plain-text table (TSV)** to save it as a tab-separated
   file that can be opened in a spreadsheet editor.
   If the uploaded file needed structural repair, select **Download fixed XML**
   to save the corrected XML file.
6. The latest successful parse is also written to
   `results/latest_results.json`. It replaces the prior result on the next
   successful parse.

## Notes

- Matching is based on XML tag and attribute names. Full source paths are
  retained in the JSON results file.
- Missing or unrecognized values are left blank; the parser does not infer them.
- OSD tax amounts use `TAX_AMOUNT/DOCUMENT_AMOUNT`; effective tax rates use the
  line-level tax summary. Registration columns are populated only from explicit
  vendor or buyer registration fields.
- Malformed XML and XML containing DTD/entity declarations are rejected.
- A log may contain a single XML document or several concatenated XML records.
- The app removes the standard browser XML-viewer notice and repairs
  concatenated records by wrapping them in one root element.
  Other malformed XML is rejected so content is not guessed or discarded.
- The original uploaded XML is processed in memory and is not saved by the app.
