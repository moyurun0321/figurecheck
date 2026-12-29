import lessons from '../../src/figurecheck/web/static/lessons/index.json';

export type Lesson = keyof typeof lessons;
export type Answer = {
  answer: string;
  lesson?: Lesson;
  step?: number;
  follow?: string;
  unmatched?: boolean;
};
type Topic = Answer & { match: RegExp };

// Specific operations come before broad topics. Only link to a chapter when it
// demonstrates the answer; the other controls have short, stand-alone replies.
const topics: Topic[] = [
  { match: /\bviolin ?plots?\b/,
    answer: 'In Setup, choose Violin plot, then a column of numbers. Add another series to compare groups. A wide section means more readings are near that value. The dot marks the median. The shape is an estimate, so check the sample size in Stats.' },
  { match: /\bstacked (?:bar|column)/,
    answer: 'Choose Stacked column or Stacked bar in Setup. Pick your category labels and first value column. Use Add series for each other part of the total. Choose parts that can be added, such as bus and train trips per day.' },
  { match: /\b(?:area|step) (graph|chart|plot)s?\b/,
    answer: 'Choose Area or Step in Setup and select two numeric columns. Area shades under a line. Step keeps each value until the next X reading, like a price that stays fixed until it changes.' },
  { match: /\b(histograms?|bins?|frequency distribution)\b/,
    answer: 'Select one numeric column in Data table and choose Make chart, or choose Histogram in Setup > Chart type. Each bar counts the values in one interval (bin). Leave the number of bins blank for automatic intervals. Use percent to compare groups of different sizes.' },
  { match: /\bbox ?plots?\b|\bbox (and )?whisker/,
    answer: 'In Setup, choose Box plot and pick the values to compare. Add another column or group by a category to compare distributions. The line in each box marks the median. Half the measurements lie inside the box. Dots beyond the whiskers are still included.' },
  { match: /\b(column|bar) (graph|chart|plot)s?\b/,
    answer: 'In Setup, choose Column for vertical bars or Horizontal bar for longer names. Pick Category labels (such as City) and Values (such as Rainfall). Each row gets its own bar. Repeated labels are not averaged.' },
  { match: /\b(combine with|combine columns|calculate (?:the )?[xy]|divide .*column|column arithmetic)\b/,
    answer: 'Combine with used two columns to make one axis. In Pro, open Setup > Calculate Y from columns. For speed, pick Distance as Y, Divide as the calculation and Time as the second column. A function like log runs after division. Choose Just this column and no function to go back. The original cells stay the same.' },
  { match: /\b(what (?:are|do) (?:all (?:of )?)?(?:these |the )?(?:different )?tabs|(?:where|how) (?:do i|to) start|first time)\b/,
    answer: 'Data table holds your measurements. Figure shows the graph. Start in Setup: pick one X column for the horizontal axis, then one or more Y columns to plot against it. Style changes the appearance. Fit adds a line or curve, Stats checks the points, and Export downloads the graph.' },
  { match: /\b(portable|project file|figurecheck file|multiple figures|duplicate (a |the )?(figure|graph)|archive\w* (a |the )?figure)\b|\.figurecheck\b/,
    answer: 'Use the figure name above the graph to create, compare or archive views. On a phone choose Figure options > Project figures. Saves > Download .figurecheck keeps all figures and measurements together. Open .figurecheck starts a separate copy.',
    lesson: 'saving-work' },
  { match: /\b(fit|fit(s|ted|ting)? (?:line|curve))\b.*\b(series|group|separate|independent)|\b(series|group)\b.*\b(fit|model|line)s?\b/,
    answer: 'In Fit, choose the series you want, then choose a model. Switch Series to set a different model for the next line. None removes only that fit. Missing one? Check visible series in Style.' },
  { match: /\b((?:multiple|another|second|extra|new|additional|separate|two|more|2|duplicate|compare|project) (?:graphs?|plots?|figures?|charts?)|archive figures?)\b/,
    answer: 'Open the figure name above the plot, or Project figures in the phone menu. New figure starts with automatic axes. Duplicate current keeps the setup. They share the measurements, but each can have its own fit. Split view only changes which views are visible.' },
  { match: /\b(compare (?:models|fits|curves)|which (?:model|fit)|validation rmse|best fit model)\b/,
    answer: 'In Pro, open Fit > Compare models. Try a straight line and a quadratic. Lower validation RMSE means smaller errors on points hidden during fitting. If the numbers are close, consider the simpler model.' },
  { match: /\b(?:monte carlo|uncertaint(?:y|ies) (?:in|on) (?:both|x and y)|propagat\w* (?:the )?errors?)\b/,
    answer: 'For X and Y errors choose Setup > Error bars > X and asymmetric errors. Enter sizes in the same units as the plotted values. In Pro, Stats > Monte Carlo uncertainty shows how a straight line could vary if the measurements were repeated.' },
  { match: /\b(?:weight\w* (?:the |my )?(?:data|points|fit|regression)|weighted least squares|orthogonal (?:fit|regression))\b/,
    answer: 'In Fit, choose Linear and open How to weight points. Ordinary gives each point equal weight. Use Weighted if you know the uncertainty in Y. Orthogonal uses uncertainty in both X and Y. Choose the error columns under Data first.' },
  { match: /\b(?:append|add|import|insert)\b.*\b(?:rows?|readings|measurements)\b/,
    answer: 'Open Data table and paste into an empty row. For a preview in this chat, type “append rows (1, 3), (2, 4)”. Match each column to a heading, then choose Apply or Cancel.' },
  { match: /\b(?:online ai|offline ai|pairing code|connect ai|connect (?:the )?(?:windows|offline)|ai (?:offline|online))\b/,
    answer: 'In FigureCheck Offline, choose Connect online AI here. Sign in on the website and paste your one-time code in the Windows app. Access lasts 30 minutes. Plotting and local help work without a connection.' },
  { match: /\b(analysis history|processed (table|data)|linked (results?|table)|process data)\b/,
    answer: 'Setup > Process data previews a calculation. Choose Create linked table and plot to keep the source intact. Open Setup > Process data > Analysis history to revisit a result or download the steps.' },
  { match: /\b(lomb[- ]scargle|periodogram|phase fold\w*|fold by period)\b/,
    answer: 'In Setup > Process data, choose Lomb–Scargle periodogram for uneven time samples. Use the candidate period in Fold by period on the original time and signal, not the power spectrum.' },
  { match: /\b(bootstrap|resampl\w*|cumulative integral|differentiat\w*|interpolat\w*|normalize|normalise|baseline subtraction|repeated trials)\b/,
    answer: 'Choose Setup > Process data. Select the operation and the source X and Y columns, then Preview calculation. Worked example opens a guide with the assumptions and a check you can reproduce.' },
  { match: /\b(custom regression|nonlinear regression|parameter bounds|initial estimates?|confidence band|prediction band|aicc|covariance matrix)\b/,
    answer: 'In Fit, use Custom regression for an equation with unknown coefficients. Set the starting values and optional bounds. Check Regression results. Interval bands distinguish the estimated mean from an individual prediction.' },
  { match: /\b(export|download|save)\b.*\b(csv|stats?|statistics)\b|\bstats? (csv|data)\b/,
    answer: 'To download statistics as a CSV, switch to Pro and choose Export > Export stat data. For an editable project, open Saves instead.',
    lesson: 'exporting', step: 4 },
  { match: /\b(resolution|dpi|pixels?|image size|width|height|font\w*)\b/,
    answer: 'Open Style > Image and text size. Set Image width and Image height in pixels and adjust Font size. For export resolution, use the gear and look under Export.',
    lesson: 'publication-ready-figures', step: 2 },
  { match: /\b(legend|rename data|fit(ted)? (line )?(name|label)|rename (the |my )?fit\w*)\b/,
    answer: 'Use Style > Legend to change Data legend label, hide Data or move the legend. To rename the fitted curve, use Fit > Fitted line label. Leave it blank for the automatic equation.',
    lesson: 'better-graphs', step: 3 },
  { match: /\b(colou?rs?|markers?)\b(?! groups)/,
    answer: 'Open Style > Colors and visible series. In the row for your series, choose its Data or Fit color. The return arrow makes the fit match the data again.' },
  { match: /\b(csv|xlsx?|tsv|excel|import\w*|upload\w*|open (a |my )?file)\b(?! (?:export|download))/,
    answer: 'On the start screen, choose your CSV, TSV or XLSX file and select Open data file. Convert old .xls files to .xlsx first. In Setup, check the X and Y columns.',
    lesson: 'csv-to-scatter-plot' },
  { match: /\b(restore|recover|undo|bring back|put .*back|reinstate|include again)\b.*\b(outlier|point|row|exclusion)|\b(removed outliers|include checked in fit)\b/,
    answer: 'Open Stats > Outliers. In Removed outliers, select the rows and choose Restore checked. For a point that stayed on the graph, use Excluded from fit > Include checked in fit instead.' },
  { match: /\b(exclude|ignore|omit)\b.*\b(point|outlier|fit|row)|\b(remove|delete|keep|hide)\b.*\b(point|outlier)|\boutliers?\b.*\b(remove|exclude|delete|keep)\b/,
    answer: 'In Stats > Outliers, check the point under Suggested points. Choose Exclude checked from fit to keep it visible in a different color. Remove checked outliers removes the row from the plot as well. Check the original reading first.',
    lesson: 'outliers-and-data-cleaning', step: 4, follow: 'How do I restore a removed point?' },
  { match: /\b(ib|steepest|shallowest|max min|min max)\b|\b(minimum|maximum|min|max|limiting) (and |or )?(\w+ )?(slope|gradient)/,
    answer: 'With Y errors and a Linear fit, go to Stats > Overview > Gradient uncertainty. Turn on the maximum and minimum lines. Automatic limits must cross every included Y bar. If no pair works, review the model and uncertainties before reporting a result.',
    lesson: 'ib-gradient-uncertainty', step: 2, follow: 'How is slope uncertainty calculated?' },
  { match: /\b(gradient|slope)\b.*\b(uncertaint|error)|\b(uncertainty|error)\b.*\b(gradient|slope)/,
    answer: 'Choose an uncertainty column under Setup > Error bars and fit a straight line. In Stats > Overview, look for Gradient uncertainty. When both limiting slopes are valid, the estimate is half their difference: (maximum - minimum) / 2.',
    lesson: 'uncertainty-calculations', step: 3 },
  { match: /\b(sem|sd|standard (deviation|error)|residual (band|spread))\b/,
    answer: 'SD measures spread. For n independent repeats, the standard error of their mean is SD divided by the square root of n. The band in Stats > Outliers shows residual spread around the trend, not the standard error of a mean.',
    lesson: 'standard-deviation-vs-standard-error', step: 2 },
  { match: /\b(error ?bars?|y errors?|uncertaint(y|ies))\b/,
    answer: 'Put one nonnegative uncertainty beside each Y value, in the same units. In Setup > Error bars, choose that column. FigureCheck switches to an error-bar plot. Check that you selected the primary Y series.',
    lesson: 'scatter-plots-and-error-bars', step: 2, follow: 'How do I show max and min gradients?' },
  { match: /\b(overfit\w*|underfit\w*|validation|fit check|ml signal)\b/,
    answer: 'In Fit, try a lower polynomial degree or fewer Fourier terms. If training error drops but validation error rises, the added complexity may be fitting noise. A repeated pattern in residuals can mean the model misses structure. The fit check is evidence, not a verdict.',
    lesson: 'polynomial-regression-degree', step: 4, follow: 'How do I read a residual plot?' },
  { match: /\b(outli\w*|iqr|unusual points?|anomal\w*)\b/,
    answer: 'Open Stats > Outliers. Check which trend is being used, then choose Residual 1.5 IQR and enable highlighting. Suggested points are unusual relative to that trend, not necessarily bad measurements.',
    lesson: 'outliers-and-data-cleaning', step: 2, follow: 'Can I exclude a point but keep it visible?' },
  { match: /\b(show|plot|display|enable|see|find|turn on)\b.*\bresiduals?\b/,
    answer: 'Select a model in Fit, then turn on Show residuals. The smaller plot below your figure shows the difference between each measurement and the fitted value at the same X.',
    lesson: 'fits-and-statistics', step: 3, follow: 'How do I read a residual plot?' },
  { match: /\b(residuals?|deviations? from the fit)\b/,
    answer: 'Choose a model in Fit and turn on Show residuals. Each residual equals measured Y minus fitted Y. Positive points sit above the curve. A repeated bend around zero suggests checking another model.',
    lesson: 'how-to-read-residual-plot', follow: 'How do I choose a fit?' },
  { match: /\b(r ?2|r squared|pearson|correlation|fit quality|coefficient of determination)\b/,
    answer: 'Fit quality shows R squared and Pearson r for the fit. R squared describes variation explained on the fitted scale. Here r compares measured and fitted values. A high score can still hide a pattern in the residuals.',
    lesson: 'interpreting-r-squared-and-correlation', step: 2 },
  { match: /\b(paired|t ?test|mann|whitney|welch|p values?|significan\w*)\b/,
    answer: "In Pro, open Stats > Compare and select two visible series. Welch's test compares means; Mann-Whitney compares ranks. Only enable matching when observations are deliberately paired. Read the effect size alongside the p-value.",
    lesson: 't-test-vs-mann-whitney', step: 2 },
  { match: /\b(compar\w* (two |2 )?(groups?|series|samples?|data ?sets?)|group tests?|effect size|statistics|stats)\b/,
    answer: 'In Pro, choose a category under Setup > Group by category, or add another Y series. Check that both are visible. In Stats > Compare, choose Series A and Series B. Only those two series are compared.',
    lesson: 'comparing-two-groups', step: 3, follow: 'Should I use a paired t-test?' },
  { match: /\b(python|code export|export code|download code)\b/,
    answer: 'Open Export > Export Python code to download a script. To copy just the equation, use Fit > Copy fitted function.',
    lesson: 'exporting', step: 4 },
  { match: /\b(pdf|png|jpe?g|svg|export\w*|download (my |the |a )?(figure|graph|plot|image)|save (as |an? )?image)\b/,
    answer: 'In Export, choose PNG, JPEG, SVG or PDF under File type. Select Export figure. Look in your browser downloads.',
    lesson: 'exporting', step: 2, follow: 'How do I change the image size?' },
  { match: /\b(sav\w*|autosav\w*|reopen|recover|project|cloud|sign in|login|log in|account)\b/,
    answer: 'Open Saves, enter a project name and choose Save now. Local saves stay in this browser. Sign in with Google for cloud saves across devices. To return later, use Open saved work on the start screen.',
    lesson: 'saving-work', step: 2 },
  { match: /\b(full screen|phone|mobile|touch|pinch|zoom)\b/,
    answer: 'On a phone, use the Figure tab and pinch with two fingers or use + and - to zoom. Tap the percentage to reset. For axis limits on the actual figure, open Tools > Style > Range and axes.' },
  { match: /\b(log log|power law|exponential|power fit)\b/,
    answer: 'In Fit, choose Log-log linear to fit the relationship between log X and log Y using positive values. Power fits a power law on the original scale. Exponential models a constant factor for equal X increments.',
    lesson: 'exponential-vs-power-law-fit', follow: 'How do I switch to log axes?' },
  { match: /\b(log|logarithm\w*|semilog)\b/,
    answer: 'Open Style > Range and axes. Turn on Log x or Log y for the axis you want. Only positive values can appear on that axis. The range sliders use the same scale.',
    lesson: 'logarithmic-axes', step: 3 },
  { match: /\b(axis limits?|bounds?|range slider|x range|y range|data range|axis range|scale the axes|crop)\b/,
    answer: 'Go to Style > Range and axes. Drag the lower and upper handles for X or Y, or type the limits in the two boxes below the slider. Use positive limits on log axes.' },
  { match: /\b(freeze|frozen|pane\w*|side by side|split screen|unfreeze|revert)\b/,
    answer: 'On desktop, right-click the Figure tab and choose Freeze current figure. Use Split view > Figure for a live view beside it. Right-click the frozen view to revert its settings or unfreeze it.' },
  { match: /\b(split by|split (a |the )?(series|data)|groups?|grouping|categories|categorical|separate series)\b/,
    answer: 'Switch to Pro in Settings. In Setup > Group by category, set Group by column to the column containing category names. Each group gets its own color. Check Style > Colors and visible series before fitting.',
    lesson: 'data-and-series', step: 3, follow: 'How do I compare two groups?' },
  { match: /\b(multiple|second|additional|extra|another|two|add|hide|visible|different)\b.*\b(series|y|x columns?|plots?|curves?|lines?)\b|\bseries\b/,
    answer: 'Choose Setup > Add another Y column and check another Y column. Use Style > Colors and visible series to hide or show each series. In Fit, select the series to analyze.',
    lesson: 'data-and-series' },
  { match: /\b(force|constrain\w*|through (a |the )?point|origin|required (fit|slope|point)|fix the slope)\b/,
    answer: 'In Fit, choose a model and check Require fit to pass through a point. Enter the required X and Y, both zero for the origin. Linear, Polynomial, Fourier and Cubic spline also support a required slope.' },
  { match: /\b(copy|clipboard)\b.*\b(equation|fit\w*|formula|function)\b/,
    answer: 'Choose a model in Fit, then select Copy fitted function. That copies the equation, not Python. For a spline, the result includes a formula for each interval.',
    lesson: 'cubic-spline-curve-fitting', step: 4 },
  { match: /\b(manual function|custom (fit|equation|function)|own (fit|equation|function)|enter a function|sin|cos|tan)\b/,
    answer: 'Choose Fit > Manual function. Enter the right side only, for example sin(x) + 0.5*x. Use * for multiplication. This plots the function you supply. For unknown coefficients, choose Fit > Custom regression instead.' },
  { match: /\b(splines?|knots?|segment boundaries)\b/,
    answer: 'Choose Fit > Cubic spline. Enter increasing X boundaries, such as 0, 2, 5, 8, or leave them blank for automatic regions. The boundaries define regions of one smooth curve, not points it must cross.',
    lesson: 'cubic-spline-curve-fitting', step: 2, follow: 'How do I copy the equation?' },
  { match: /\b(fourier|periodic|cycles?|harmonic\w*)\b/,
    answer: 'Choose Fit > Fourier, start with one term and show residuals. Increase Terms only if the residuals and validation results support the extra detail.',
    lesson: 'fourier-curve-fitting-periodic-data', follow: 'What does overfitting mean?' },
  { match: /\b(quadratic|polynomial\w*|degree|cubic|quartic|parabola)\b/,
    answer: 'Choose Fit > Polynomial. Set degree 2 for a quadratic, 3 for a cubic or 4 for a quartic. Check the residuals and validation evidence before increasing the degree.',
    lesson: 'polynomial-regression-degree', follow: 'What does the fit check mean?' },
  { match: /\b(linear|regression|trend ?line|best fit|slope|gradient|intercept)\b/,
    answer: 'Open Fit > Fit model > Linear. The equation is y = mx + c, where m is the slope and c is the intercept. Use Copy fitted function for more digits. Check Show residuals for a systematic bend.',
    lesson: 'choosing-a-curve-fit', follow: 'Can I force the line through the origin?' },
  { match: /\b(fit\w*|models?|curves?)\b/,
    answer: 'In Fit, choose a model that matches the relationship you expect. Try Linear for a straight trend or Polynomial with degree 2 for one bend. Turn on Show residuals to check what the model misses.',
    lesson: 'choosing-a-curve-fit', follow: 'How do I read residuals?' },
  { match: /\b(labels?|units?|axis titles?|title|rename ax\w*)\b/,
    answer: 'Open Style and edit Title, X-axis label or Y-axis label. Include units, for example Time (s). Editing a label does not convert your data.',
    lesson: 'scientific-axis-labels-and-units', step: 2 },
  { match: /\b(review\w*|warnings?|improve|better graph|publication)\b/,
    answer: 'Open Export > Check before exporting to check the figure for issues such as missing axis units. Update labels in Style and inspect residuals in Fit. Review flags are suggestions, not proof of an error.',
    lesson: 'better-graphs' },
  { match: /\b(formulas?|functions?|average|mean|sum|calculat\w*|autocomplete|autofill|fx|xlookup|sumif[s]?|countif[s]?)\b/,
    answer: 'In Data table, choose fx to browse functions or type =AVE in an empty cell and press Tab for AVERAGE. Drag across the values and press Enter. For example, =AVERAGE(B1:B8) takes the mean of eight values. Keep the formula outside its input range.',
    lesson: 'spreadsheet-formulas', step: 3 },
  { match: /\b(paste|copy|fill|select\w*|rows?|columns?|cells?|spreadsheet|edit\w*|table|undo)\b/,
    answer: 'In Data table, click a cell to edit or paste a block. Drag across the cells you want, or use Range on a phone. Choose Make chart for a histogram of one numeric column, bars for names and values, or a scatter plot for pairs of numbers.',
    lesson: 'spreadsheet-editing', step: 2 },
  { match: /\b(settings|theme|dark mode|light mode|language|pro|simple|workspace)\b/,
    answer: 'Open the gear above the tabs. Under Appearance, use Workspace mode for Simple or Pro, or change Theme and UI size. Language has its own section. On phones, open Tools first.' },
  { match: /\b(scatter\w*|line (graph|chart|plot)|graph type)\b/,
    answer: 'Under Setup > Chart type, choose Scatter for separate observations or Line to connect an ordered sequence. For a fitted line instead, choose Fit > Linear.',
    lesson: 'scatter-plot-vs-line-graph' },
  { match: /\b(get started|start|plot|chart|graph|axes|axis|blank|add data|enter data|type data)\b/,
    answer: 'Choose Start with blank table. Enter one pair per row, for example time in X and distance in Y. Choose Make chart to plot the filled columns. Setup changes which values to plot; Style changes how the graph looks.',
    lesson: 'getting-started', follow: 'How do I add error bars?' },
];

export function helpAnswer(question: string, previous?: Answer): Answer {
  const query = question.normalize('NFKC').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
  if (/^(hi|hey|hello|help|help me|what can you do|how do i use figurecheck)$/.test(query)) {
    return { answer: 'I can help with plotting, fits, statistics, saving and exports. What are you trying to do?', follow: 'How do I make my first plot?' };
  }
  if (previous?.lesson && /^(what s next|what next|next( step)?|go on|then what|continue|more|step [1-4])$/.test(query)) {
    const lesson = lessons[previous.lesson];
    const step = query.startsWith('step ') ? Number(query.slice(-1)) : (previous.step ?? 1) + 1;
    const part = lesson.steps[step - 1];
    return { lesson: previous.lesson, step: part ? step : 1,
      answer: part ? `Step ${step} of 4: ${part.name}. ${part.text}` : 'That was the last step. Open the guide to try the example in FigureCheck.' };
  }
  if (previous?.lesson === 'outliers-and-data-cleaning' && /\b(undo|restore|recover|reverse)( it| them| that)?$|\b(bring|put) (it|them) back$/.test(query)) {
    return helpAnswer('restore a point');
  }
  if (previous?.lesson === 'outliers-and-data-cleaning' && /\b(remove|delete|exclude)( it| them| that)?( from (the )?fit)?$/.test(query)) {
    return helpAnswer('exclude an outlier');
  }
  if (/\b(import|upload)\b.*\b(error bars?|uncertainty)\b/.test(query)) return helpAnswer('error bars');
  if (/\b(thanks|thank you)\b$/.test(query)) return { answer: "You're welcome. What else would you like to do?" };
  const topic = topics.find(item => item.match.test(query));
  if (topic) return topic;
  return { unmatched: true, answer: 'I couldn’t match that to a FigureCheck control. Which part are you working on: the data table, graph, fit, statistics or export?' };
}

export function lessonLink({ lesson, step = 1 }: Answer) {
  if (!lesson) return null;
  const { title, steps } = lessons[lesson];
  return { url: `/tutorial/${lesson}?step=${step}#watch`, title, chapter: steps[step - 1].name };
}
