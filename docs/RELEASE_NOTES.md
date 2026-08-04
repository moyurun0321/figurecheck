# FigureCheck v0.21.5 Release Notes

Build timestamp: `20260804-175738`

FigureCheck v0.21.5 adds step-by-step guided popups to every hands-on tutorial practice.

## Release highlights

- Opens a four-step guide automatically when a user launches any Try this in FigureCheck activity.
- Tailors the final step to the lesson, including formulas, grouping, error bars, gradients, fits, outliers, comparisons, saving, and export.
- Opens the relevant control tab, workspace panel, and Stats subpage before highlighting each target.
- Provides Back, Next, Skip guide, Finish, keyboard-arrow, and Escape controls.
- Remembers completion for the current practice session so normal edits and figure refreshes do not restart the guide.
- Adds a compact Guide button that replays the walkthrough whenever the user needs it.
- Positions the popup beside its highlighted target on desktop and in a stable bottom panel on small screens.
- Keeps ordinary non-tutorial projects free of tutorial controls and overlays.

## Accessibility and behavior

The guide uses a labeled dialog, visible progress, keyboard navigation, a clear focus outline, and
text-only lesson instructions. It never performs scientific choices or removes data for the user.

## Distribution note

The public web application and local source use v0.21.5. The Windows package remains the most
recent separately built desktop artifact until v0.21.5 is rebuilt and signed.
