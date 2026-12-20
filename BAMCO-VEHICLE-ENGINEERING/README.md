# BAMCO Vehicle Engineering Intelligence Platform — Phase 1
مدیریت ساختار محصول BAC X3 PRO.
- BOM.xlsx is authoritative for 836 distinct production part numbers and 1,032 consumption records.
- Module workbook defines 8 mega modules and 75 systems. Exact code matches are distinguished from suggested mappings; unresolved records remain explicitly unassigned. No reference part number replaces a production identifier.
- Regulatory BOM is joined only on exact part number. Certificate presence is not current compliance verification. The supplied source files and raw manuals/ECU program are not part of this deployment.
- Static site: open with a web server, e.g. `python -m http.server 8000` from this folder. No backend. Review edits and notes persist only in the current browser; export/import review JSON for backup. CSV export includes current filters.
- To regenerate from the supplied local workbooks: `python build_data.py /path/to/inputs data` (requires openpyxl). Keep the original data files in your authorized workspace.
