# FigureCheck v0.22.0 Release Notes

Build timestamp: `20260804-182409`

FigureCheck v0.22.0 makes graph setup work directly from the spreadsheet.

## Release highlights

- Select a column by clicking its spreadsheet letter.
- Use Shift to select a continuous range or Ctrl/Command to select columns individually.
- Choose **Make chart** to use the first selected column as X and every remaining column as a Y series.
- Assign individual columns with **Set as X**, **Set as Y**, **Add series**, **Use as uncertainty**, and **Split by**.
- Show X, Y, uncertainty, and split roles directly beside each column letter.
- Update ordinary column controls and graph labels automatically after a spreadsheet assignment.
- Keep spreadsheet edits saved before rebuilding the graph from the selected columns.

## Accessibility and behavior

Categorical columns can be used for **Split by**. X, Y, uncertainty, and additional plotted
series remain numeric-only, with a clear inline message when a categorical column is selected.

## Distribution note

The public web application and local source use v0.22.0. The Windows package remains the most
recent separately built desktop artifact until v0.22.0 is rebuilt and signed.
