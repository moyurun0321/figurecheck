# FigureCheck v0.21.4 Release Notes

Build timestamp: `20260804-173547`

FigureCheck v0.21.4 makes maximum/minimum gradient uncertainty visible on the graph as well as in the statistical summary.

## Release highlights

- Added a Stats overview option to draw the calculated minimum- and maximum-gradient lines.
- Uses the exact error-bar endpoints from the reported calculation, so the graph and exported statistics agree.
- Labels the limiting lines with their slopes and gives them distinct purple and orange styles.
- Applies the current series, category group, and visible X range before calculating the lines.
- Disables the option when there is no valid Y-error column or when transformed/calculated Y values require propagated uncertainty.
- Avoids invalid limiting lines on logarithmic axes when an endpoint is nonpositive.
- Preserves the overlay in saved projects, shared web URLs, and exported Python code.
- Updates the uncertainty tutorial and all supported desktop languages for the new control.

## Method note

The limiting-line display uses symmetric Y error bars at the minimum and maximum X values. It does
not include X uncertainty and does not replace regression uncertainty. For transformed or calculated
Y values, users should provide a correctly propagated uncertainty column before applying the method.

## Distribution note

The public web application and local source use v0.21.4. The Windows package remains the most
recent separately built desktop artifact until v0.21.4 is rebuilt and signed.
