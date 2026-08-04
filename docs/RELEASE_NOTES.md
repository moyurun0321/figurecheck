# FigureCheck v0.17.0 Release Notes

Build timestamp: `20260804-105236`

FigureCheck v0.17.0 adds safe spreadsheet calculations, reliable browser exports, and a larger
beginner-friendly tutorial library.

## Release highlights

- Desktop and web tables accept formulas such as `=A1+B1`, `=AVERAGE(A1:A10)`, `=SUM(...)`,
  `=SQRT(...)`, and other documented arithmetic and summary functions.
- Formula evaluation uses a restricted parser. It cannot run Python, open files, or access the
  network, and errors leave the existing working table unchanged.
- Formulas remain editable after calculation and are retained in saved desktop FigureCheck
  projects.
- Export Python code is available in both Simple and Pro mode.
- Browser exports now validate the response before downloading. Invalid figures display a clear
  in-app error instead of creating a failed `download.htm` item.
- Exported figures, Python scripts, and statistics use descriptive versioned filenames.
- New tutorials explain spreadsheet formulas and practical scientific graph design. The sitemap
  automatically includes all six tutorial pages.

## Distribution note

The public web application and local source use v0.17.0. The Windows package remains the most
recent separately built desktop artifact until v0.17.0 is rebuilt and signed.
