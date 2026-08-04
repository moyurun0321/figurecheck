# FigureCheck v0.20.0 Release Notes

Build timestamp: `20260804-140726`

FigureCheck v0.20.0 adds endpoint maximum/minimum-gradient uncertainty calculations and two
worked uncertainty guides for general scientific use and IB Physics.

## Release highlights

- Desktop and web Stats now calculate the best, maximum, and minimum gradients from a selected
  symmetric Y-error column.
- Gradient uncertainty is reported as half the maximum-minus-minimum range, together with its
  percentage of the best-fit gradient.
- Repeated endpoint X values use the full outer error-bar envelope instead of depending on row
  order.
- The result is calculated separately for the selected visible series and exported in statistical
  CSV files with its method note.
- FigureCheck refuses to reuse raw uncertainty after a Y transformation or calculated Y axis and
  instead asks for a properly propagated uncertainty column.
- A general uncertainty guide explains measurement uncertainty, propagation, error bars, gradient
  bounds, and the distinction from regression standard error.
- A separate IB Physics guide provides max/min-gradient working, reporting guidance, limitations,
  and links to current official IB context and an official markscheme example.
- A new crawlable 1200 x 675 scientific example image shows the best, maximum, and minimum lines
  through Y error bars and is included in the image-aware sitemap.

## Method limitation

The endpoint method uses symmetric Y uncertainties at the minimum and maximum X values. It does
not include X uncertainty, asymmetric intervals, covariance, or uncertainty introduced by a
transformation. Those cases require propagated inputs or an errors-in-variables method.

## Distribution note

The public web application and local source use v0.20.0. The Windows package remains the most
recent separately built desktop artifact until v0.20.0 is rebuilt and signed.
