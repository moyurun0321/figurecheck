# FigureCheck v0.20.1 Release Notes

Build timestamp: `20260804-144422`

FigureCheck v0.20.1 reorganizes the learning centre so its growing tutorial library is easier to
browse, search, and understand on desktop and mobile screens.

## Release highlights

- Tutorials are separated into six stable topic sections: Start here, Data and spreadsheets,
  Graph design and uncertainty, Fits and data quality, Statistical comparisons, and Export and
  saving.
- The learning-centre page presents each topic as its own full-width band with a short description,
  guide count, and focused card grid.
- A client-side search filters tutorial titles, descriptions, labels, and categories immediately
  without sending the query to the server.
- Search results report the visible guide count and provide a clear no-results state.
- Individual guide sidebars use compact disclosure groups. Only the current guide's topic is open
  initially, replacing the cluttered flat list of every tutorial.
- Mobile navigation uses structured topic controls rather than a long wrapping row of tutorial
  chips.
- Every tutorial remains available at its existing stable URL, so bookmarks, search results, and
  sitemap entries do not break.
- The learning-centre structured data now describes its six topic collections.

## Distribution note

The public web application and local source use v0.20.1. The Windows package remains the most
recent separately built desktop artifact until v0.20.1 is rebuilt and signed.
