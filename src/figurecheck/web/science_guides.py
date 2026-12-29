from __future__ import annotations

from dataclasses import dataclass
from html import escape

from figurecheck import __build_timestamp__
from figurecheck.web.ui import build_label, page, site_header
from figurecheck.web.labs import LABS, EXPERIMENTS, PRACTICE, lab_table


@dataclass(frozen=True)
class ScienceGuide:
    slug: str
    title: str
    category: str
    description: str
    answer: str
    sections: tuple[tuple[str, str], ...]
    example_title: str
    example: str
    mistakes: tuple[str, ...]
    practice_slug: str
    practice_label: str
    image: str
    image_alt: str
    sources: tuple[tuple[str, str], ...]
    related: tuple[str, ...]


GUIDES = (
    ScienceGuide(
        slug="accuracy-vs-precision-random-systematic-error",
        title="Accuracy vs precision: random and systematic error explained",
        category="Measurement fundamentals",
        description="Learn the difference between accuracy and precision, identify random and systematic error, and decide how each affects a scientific graph.",
        answer="Accuracy describes closeness to an accepted value; precision describes how closely repeated measurements agree. Random error mainly increases spread, while systematic error shifts measurements in a consistent direction.",
        sections=(
            ("Four ideas that should not be mixed up", "A measurement can be precise but inaccurate when repeated values cluster tightly around the wrong value. It can be accurate on average but imprecise when repeated values are widely scattered. Random variation is visible in repeated measurements; a calibration offset, zero error, or consistently flawed method can create systematic error."),
            ("What a graph can and cannot reveal", "Scatter and error bars can show variability and precision. They cannot prove accuracy unless the measurements are compared with a reliable reference. Repeating a measurement helps characterize random variation, but repetition alone does not remove a systematic bias."),
        ),
        example_title="Worked example: a miscalibrated balance",
        example="A balance reports 10.42 g, 10.41 g, and 10.42 g for a 10.00 g reference mass. The readings are precise because they agree closely, but inaccurate because they are all high by about 0.42 g. The narrow spread is random uncertainty; the offset suggests systematic error.",
        mistakes=("Calling every difference a human error", "Using more repeats as a cure for calibration bias", "Treating a small standard deviation as proof of accuracy"),
        practice_slug="scatter-plots-and-error-bars",
        practice_label="Plot repeated measurements and error bars",
        image="scientific-scatter-plot-with-error-bars.png",
        image_alt="Scientific scatter plot with vertical uncertainty bars",
        sources=(("OpenStax Chemistry 2e: measurement uncertainty, accuracy and precision", "https://openstax.org/books/chemistry-2e/pages/1-5-measurement-uncertainty-accuracy-and-precision"), ("University of Maryland: random and systematic error", "https://physics.umd.edu/courses/Phys276/Hill/Information/Notes/ErrorAnalysis.html")),
        related=("absolute-relative-percentage-uncertainty", "repeated-measurements-mean-standard-deviation"),
    ),
    ScienceGuide(
        slug="absolute-relative-percentage-uncertainty",
        title="Absolute, relative and percentage uncertainty",
        category="Measurement fundamentals",
        description="Calculate absolute, relative, and percentage uncertainty with formulas, units, and a worked scientific example.",
        answer="Absolute uncertainty has the same unit as the measurement. Relative uncertainty is absolute uncertainty divided by the magnitude of the measured value, and percentage uncertainty is that ratio multiplied by 100%.",
        sections=(
            ("The three forms", "Write a result as value plus or minus absolute uncertainty. Divide the absolute uncertainty by the absolute value of the measurement to obtain relative uncertainty. Multiply by 100 to express the same ratio as a percentage. Relative and percentage uncertainty have no physical unit."),
            ("When each form is useful", "Absolute uncertainty belongs beside a reported measurement and on an error bar. Percentage uncertainty makes measurements with different scales or units easier to compare. A percentage is undefined when the measured value is zero, so report the absolute uncertainty and explain the situation instead."),
        ),
        example_title="Worked example: timing an oscillation",
        example="For T = 2.40 plus or minus 0.06 s, the relative uncertainty is 0.06 / 2.40 = 0.025. The percentage uncertainty is 2.5%. A clear report is T = (2.40 plus or minus 0.06) s, or 2.5% uncertainty.",
        mistakes=("Giving absolute uncertainty without its unit", "Dividing by the uncertainty instead of the measured value", "Reporting many unsupported decimal places"),
        practice_slug="uncertainty-calculations",
        practice_label="Calculate and graph uncertainty",
        image="uncertainty-max-min-gradient.png",
        image_alt="Graph showing best, maximum and minimum acceptable gradients",
        sources=(("OpenStax Chemistry 2e: measurement uncertainty", "https://openstax.org/books/chemistry-2e/pages/1-5-measurement-uncertainty-accuracy-and-precision"), ("NIST Technical Note 1297: evaluating and expressing uncertainty", "https://www.nist.gov/pml/nist-technical-note-1297")),
        related=("uncertainty-propagation", "significant-figures-and-uncertainty"),
    ),
    ScienceGuide(
        slug="uncertainty-propagation",
        title="How to propagate uncertainty through calculations",
        category="Measurement fundamentals",
        description="A practical guide to uncertainty propagation for sums, products, powers, and functions, with worked examples and assumptions.",
        answer="For independent uncertainties, combine absolute uncertainties in quadrature for addition or subtraction, and combine relative uncertainties in quadrature for multiplication or division. Derivative-based propagation provides the general rule.",
        sections=(
            ("A defensible general rule", "If a result f depends on measured inputs, approximate its variance by summing each input variance multiplied by the square of the corresponding partial derivative. This first-order method assumes uncertainties are reasonably small. Correlated inputs require covariance terms and should not be treated as independent."),
            ("Common classroom rules", "For z = x plus or minus y, combine independent absolute uncertainties as the square root of ux squared plus uy squared. For z = xy or x/y, apply the same quadrature rule to relative uncertainties. For z = x to the power n, the relative uncertainty is approximately the magnitude of n times the relative uncertainty in x."),
        ),
        example_title="Worked example: area from two lengths",
        example="Let L = 5.00 plus or minus 0.05 cm and W = 2.00 plus or minus 0.02 cm. A = 10.00 cm squared. The relative uncertainty is sqrt((0.05/5.00)^2 + (0.02/2.00)^2) = 0.0141, so uA is about 0.14 cm squared. Report A = (10.00 plus or minus 0.14) cm squared.",
        mistakes=("Adding percentage uncertainties for independent measurements without stating that a worst-case rule is intended", "Ignoring correlations between derived quantities", "Applying a linear approximation across very large uncertainties"),
        practice_slug="uncertainty-calculations",
        practice_label="Try uncertainty calculations",
        image="uncertainty-max-min-gradient.png",
        image_alt="Maximum and minimum gradient uncertainty visual",
        sources=(("NIST Technical Note 1297", "https://www.nist.gov/pml/nist-technical-note-1297"), ("JCGM 100:2008 Guide to the Expression of Uncertainty in Measurement", "https://www.bipm.org/en/committees/jc/jcgm/publications")),
        related=("absolute-relative-percentage-uncertainty", "choosing-error-bars-sd-sem-confidence-interval"),
    ),
    ScienceGuide(
        slug="significant-figures-and-uncertainty",
        title="Significant figures and uncertainty: how to report results",
        category="Measurement fundamentals",
        description="Report scientific measurements with sensible significant figures, decimal places, units, and uncertainty.",
        answer="Round the uncertainty to one or two significant figures, then round the measured value to the same decimal place as the uncertainty. Preserve extra digits during calculations and round only the final result.",
        sections=(
            ("Match the value to its uncertainty", "The uncertainty determines the meaningful final decimal place. If an uncertainty is 0.3 cm, reporting a value as 12.34781 cm implies unsupported precision. A consistent result is 12.3 plus or minus 0.3 cm. Two significant figures in the uncertainty can be useful when its leading digit is small or when a stated convention requires it."),
            ("Keep guard digits while calculating", "Premature rounding can change a fitted gradient, propagated uncertainty, or final comparison. Store and calculate with additional digits, then format the reported result at the end. Significant figures communicate measurement resolution; they do not make uncertain data more accurate."),
        ),
        example_title="Worked example: rounding a fitted result",
        example="A calculation gives 9.82641 plus or minus 0.14682 m/s squared. Rounding the uncertainty to two significant figures gives 0.15 m/s squared, so round the value to the hundredths place: 9.83 plus or minus 0.15 m/s squared.",
        mistakes=("Rounding every intermediate calculation", "Matching significant figures but not decimal places", "Using extra displayed digits to imply higher-quality measurements"),
        practice_slug="scientific-axis-labels-and-units",
        practice_label="Format labels and units in a graph",
        image="scientific-scatter-plot-with-error-bars.png",
        image_alt="Scientific graph with clearly labelled axes and uncertainty bars",
        sources=(("OpenStax Chemistry 2e: significant figures in measurement", "https://openstax.org/books/chemistry-2e/pages/1-5-measurement-uncertainty-accuracy-and-precision"), ("OpenStax College Physics 2e: accuracy, precision and significant figures", "https://openstax.org/books/college-physics-2e/pages/1-3-accuracy-precision-and-significant-figures")),
        related=("absolute-relative-percentage-uncertainty", "scientific-figure-caption-examples"),
    ),
    ScienceGuide(
        slug="repeated-measurements-mean-standard-deviation",
        title="Repeated measurements: mean, range and standard deviation",
        category="Data analysis",
        description="Summarize repeated measurements using the mean and sample standard deviation, and understand what each statistic says.",
        answer="Use the mean to estimate the centre of repeated measurements and sample standard deviation to describe their spread. Report the number of repeats and inspect the distribution rather than relying on one summary number.",
        sections=(
            ("What the mean and standard deviation answer", "The arithmetic mean estimates a central value. Sample standard deviation measures typical spread around that mean and uses n minus 1 in its denominator. Neither statistic automatically identifies instrument bias, and both can be affected by outliers or a skewed distribution."),
            ("Show the measurements as well as the summary", "For small datasets, plot every point. For larger datasets, a distribution plot or transparent scatter can reveal clustering, gaps, and unusual observations hidden by a mean and error bar. Never delete an observation only because it changes the mean; investigate and document a scientific reason."),
        ),
        example_title="Worked example: five repeat times",
        example="For 2.1, 2.2, 2.0, 2.1, and 2.6 s, the mean is 2.20 s and the sample standard deviation is about 0.235 s. The 2.6 s value deserves inspection, but it should not be removed automatically. Record any procedural evidence before deciding how to treat it.",
        mistakes=("Reporting a mean without the number of repeats", "Confusing sample standard deviation with standard error", "Removing the highest and lowest values by default"),
        practice_slug="standard-deviation-vs-standard-error",
        practice_label="Compare SD and SEM on a graph",
        image="two-independent-group-distributions.png",
        image_alt="Two groups shown as individual observations and distributions",
        sources=(("NIST/SEMATECH e-Handbook: measures of scale", "https://www.itl.nist.gov/div898/handbook/eda/section3/eda356.htm"), ("OpenStax Introductory Statistics: measures of variation", "https://openstax.org/books/introductory-statistics-2e/pages/2-7-measures-of-the-spread-of-the-data")),
        related=("choosing-error-bars-sd-sem-confidence-interval", "accuracy-vs-precision-random-systematic-error"),
    ),
    ScienceGuide(
        slug="choosing-error-bars-sd-sem-confidence-interval",
        title="Choosing error bars: SD, SEM or confidence interval?",
        category="Data analysis",
        description="Choose and label standard deviation, standard error, or confidence-interval error bars according to the scientific question.",
        answer="Use SD to describe variability among observations, SEM to describe uncertainty in an estimated mean, and a confidence interval to show a range from a stated estimation procedure. Always label which quantity the bars represent.",
        sections=(
            ("The choice follows the claim", "If the graph is meant to show how variable individual measurements are, standard deviation is usually the relevant summary. If it is about precision of an estimated mean, SEM may be relevant, although a confidence interval is often easier to interpret. A confidence interval is not a fixed probability that the true value lies inside one computed interval."),
            ("Error bars are not a significance test", "Overlap or non-overlap of plotted bars is not a universal hypothesis test. The interpretation depends on what the bars represent, sample size, study design, and dependence between measurements. Use a suitable statistical comparison and report its effect size when the question is about group differences."),
        ),
        example_title="Worked example: repeated plant heights",
        example="A class measures 20 plants in each treatment. Plot mean plus or minus SD to show plant-to-plant variability. Plot a 95% confidence interval when emphasizing uncertainty in each treatment mean. State the sample size and interval method in the caption.",
        mistakes=("Leaving the error-bar type unstated", "Using SEM to make variable data look more consistent", "Declaring significance from visual overlap alone"),
        practice_slug="scatter-plots-and-error-bars",
        practice_label="Build and label an error-bar graph",
        image="scientific-scatter-plot-with-error-bars.png",
        image_alt="Scientific observations with vertical error bars",
        sources=(("NIST/SEMATECH e-Handbook: confidence limits", "https://www.itl.nist.gov/div898/handbook/eda/section3/eda352.htm"), ("OpenStax Introductory Statistics: confidence intervals", "https://openstax.org/books/introductory-statistics-2e/pages/8-introduction")),
        related=("repeated-measurements-mean-standard-deviation", "writing-scientific-results-section"),
    ),
    ScienceGuide(
        slug="linearizing-experimental-data",
        title="How to linearize experimental data without misleading yourself",
        category="Data analysis",
        description="Use logarithms and reciprocal transformations to test physical relationships while checking assumptions and residuals.",
        answer="Linearization transforms a proposed model into a straight-line form. Choose the transformation from scientific theory, fit and inspect the transformed relationship, and remember that transformed residuals and uncertainties do not behave like those on the original scale.",
        sections=(
            ("Start from a model, not a desired straight line", "For y = A exp(kx), plotting ln(y) against x gives slope k and intercept ln(A). For y = A x to the power n, plotting ln(y) against ln(x) gives slope n. Reciprocal forms can linearize some inverse relationships. Values outside a transform's domain must be handled scientifically, not silently discarded."),
            ("Check the original scale too", "A line that looks convincing after transformation can still fit poorly where the original response matters most. Compare residuals, uncertainty, and predictions on the original scale. If measurement errors are additive on the original scale, a log transform changes their structure and may require a different fitting method."),
        ),
        example_title="Worked example: testing a power law",
        example="Suppose theory proposes y = A x^n and all values are positive. Plot log(y) against log(x). A linear gradient of 1.8 estimates n = 1.8, while the intercept estimates A after reversing the logarithm. Then graph the resulting power-law curve against the untransformed data and inspect residuals.",
        mistakes=("Taking logarithms of zero or negative values", "Choosing a transform only because it raises R-squared", "Reporting transformed coefficients without converting them back"),
        practice_slug="logarithmic-axes",
        practice_label="Try logarithmic axes and transformations",
        image="linear-versus-logarithmic-scale.png",
        image_alt="Comparison of linear and logarithmic axes for the same data",
        sources=(("NIST/SEMATECH e-Handbook: transformations", "https://www.itl.nist.gov/div898/handbook/eda/section3/eda35f.htm"), ("NIST/SEMATECH e-Handbook: residual analysis", "https://www.itl.nist.gov/div898/handbook/pri/section2/pri24.htm")),
        related=("choosing-error-bars-sd-sem-confidence-interval", "writing-scientific-results-section"),
    ),
    ScienceGuide(
        slug="independent-dependent-control-variables",
        title="Independent, dependent and control variables",
        category="Experimental design",
        description="Identify independent, dependent, controlled, and confounding variables, then map them correctly onto a scientific graph.",
        answer="The independent variable is deliberately changed or used as the predictor; the dependent variable is measured as the response. Control variables are held consistent, while confounders vary with the predictor and can create an alternative explanation.",
        sections=(
            ("Map the experiment before plotting", "In a controlled experiment, place the independent variable on the x-axis and the dependent variable on the y-axis. Record controls and conditions in the method, even when they do not appear on the graph. In observational work, predictor and response are often more honest terms because the study may not establish causation."),
            ("Groups, repeats and confounders", "A categorical treatment can define separate series or x-axis groups. Biological or technical repeats should remain identifiable. A variable is not controlled merely because it was measured; design or analysis must prevent it from explaining the apparent relationship."),
        ),
        example_title="Worked example: light and photosynthesis",
        example="If light intensity is changed and oxygen production is measured, intensity is the independent variable and oxygen production is the dependent variable. Temperature, plant species, exposure time, and carbon dioxide availability may need control. A temperature drift correlated with lamp intensity is a possible confounder.",
        mistakes=("Calling every x-axis variable independent in an observational study", "Treating a control group as the same thing as a controlled variable", "Changing several conditions together and attributing the result to one"),
        practice_slug="data-and-series",
        practice_label="Organize variables and series",
        image="scientific-scatter-plot-with-error-bars.png",
        image_alt="Scientific graph with predictor on the horizontal axis and response on the vertical axis",
        sources=(("OpenStax Biology 2e: the process of science", "https://openstax.org/books/biology-2e/pages/1-1-the-science-of-biology"), ("OpenStax Psychology 2e: analyzing findings", "https://openstax.org/books/psychology-2e/pages/2-3-analyzing-findings")),
        related=("repeated-measurements-mean-standard-deviation", "scientific-figure-caption-examples"),
    ),
    ScienceGuide(
        slug="writing-scientific-results-section",
        title="How to write a scientific results section",
        category="Scientific communication",
        description="Write a clear scientific results section that reports patterns, estimates, uncertainty, tests, and figures without overclaiming.",
        answer="A results section states what was observed, quantifies the important pattern, points readers to the relevant figure or table, and reports uncertainty or statistical evidence. Interpretation belongs in the discussion unless the required format combines them.",
        sections=(
            ("Lead with the result, then support it", "Begin a paragraph with the main observed pattern. Add the estimate, units, uncertainty or interval, sample size, and statistical comparison that support it. Refer to a figure by number and describe the finding rather than narrating every point. Report null and unexpected results as carefully as positive ones."),
            ("Keep the claim proportional to the design", "A correlation does not by itself establish causation. A small p-value is not the size or importance of an effect. Name the test, estimate the effect, report uncertainty, and state any multiple-comparison correction or model assumptions that materially affect the reading."),
        ),
        example_title="Example result sentence",
        example="Mean growth was 2.4 cm greater in the treatment group than in the control group (95% CI 1.1 to 3.7 cm; n = 24 per group; Figure 2). This sentence states the direction, magnitude, uncertainty, sample size, and figure location without claiming a mechanism.",
        mistakes=("Repeating every value already visible in a table", "Using significant as a synonym for large or important", "Introducing new methods or unsupported causal explanations"),
        practice_slug="publication-ready-figures",
        practice_label="Create a figure for a results section",
        image="two-independent-group-distributions.png",
        image_alt="Two scientific groups displayed for comparison",
        sources=(("Monash University: science lab report guide", "https://www.monash.edu/student-academic-success/excel-at-writing/annotated-assessment-samples/science/science-lab-report"), ("MIT OpenCourseWare: guide to writing a laboratory report", "https://ocw.mit.edu/courses/20-109-laboratory-fundamentals-in-biological-engineering-fall-2007/pages/assignments/guide_lab_report-htm/")),
        related=("scientific-figure-caption-examples", "choosing-error-bars-sd-sem-confidence-interval"),
    ),
    ScienceGuide(
        slug="scientific-figure-caption-examples",
        title="How to write a scientific figure caption",
        category="Scientific communication",
        description="Write a self-contained scientific figure caption that identifies the result, variables, sample, uncertainty, and analysis.",
        answer="A useful caption lets the figure stand on its own: state what is shown, identify groups and variables, define symbols and error bars, give sample size, and briefly name the analysis. Do not use the caption as a second discussion section.",
        sections=(
            ("A practical caption structure", "Start with a short finding-oriented title or opening sentence. Describe what each panel, marker, line, or color represents. Define abbreviations and state exactly what error bars or shaded bands mean. Add sample size and essential statistical details that are not already clear from the axes or legend."),
            ("Make the graphic and caption work together", "Axes carry variable names and units; the legend distinguishes series; the caption supplies experimental and analytical context. Avoid duplicating all axis text in prose. Check that a reader can understand the figure without searching the main text for basic definitions."),
        ),
        example_title="Example caption",
        example="Figure 2. Temperature increased linearly with heating time. Points show three independent trials; bars show mean plus or minus one standard deviation (n = 3). The solid line is an ordinary least-squares fit over 0 to 300 s; the shaded band shows the fitted 95% confidence interval.",
        mistakes=("Writing only a title such as Results", "Failing to define error bars or shaded bands", "Claiming that a fitted line proves the proposed mechanism"),
        practice_slug="publication-ready-figures",
        practice_label="Build a publication-ready figure",
        image="scientific-scatter-plot-with-error-bars.png",
        image_alt="Publication-style scientific graph with labels, legend and error bars",
        sources=(("Purdue Engineering: using visuals and figure captions", "https://engineering.purdue.edu/ERG/guide/Visuals"), ("University of Wisconsin: guide to scientific reports", "https://lakeslab.ep.wisc.edu/RptGuide.html")),
        related=("writing-scientific-results-section", "significant-figures-and-uncertainty"),
    ),
)


def _lab_guide(lab):
    fit, result = lab.analyze()
    x, y = lab.labels
    return ScienceGuide(
        slug=lab.slug, title=lab.title, category=lab.topic, description=lab.question,
        answer=f"{lab.relation}. Plot {y} against {x}. {lab.interpretation}",
        sections=(("Prepare the measurements", lab.setup), ("Try a change", lab.challenge)),
        example_title=f"{lab.result}: {result:.5g} {lab.unit}".strip(),
        example=f"Fitting the {len(lab.rows)} simulated observations gives {fit.copy_text}. "
                f"Here x is {x} and y is {y}. The fitted R² is {fit.r_squared:.6f}; "
                "the number of digits shown is for checking the calculation, not a statement of measurement precision.",
        mistakes=(lab.mistake, "Reporting a derived value without the units or assumptions of the model."),
        practice_slug=lab.slug, practice_label="Open this experiment", image=lab.image,
        image_alt=f"{y} versus {x} with a {lab.fit.lower()} fit to simulated measurements",
        sources=(lab.source,), related=("linearizing-experimental-data", "choosing-error-bars-sd-sem-confidence-interval"),
    )


def _activity(slug, title, question, answer, sections, worked, mistakes, alt, sources, related):
    return ScienceGuide(
        slug=slug, title=title, category="Working with measurements", description=question, answer=answer,
        sections=sections, example_title=PRACTICE[slug][1], example=worked, mistakes=mistakes,
        practice_slug=slug, practice_label="Try the calculation", image=f"process-{slug}.png",
        image_alt=alt, sources=sources, related=related,
    )


PROCESSING_GUIDES = (
    _activity("position-velocity-displacement", "From position to velocity and back",
        "How do you get velocity from a table of positions, and why does integrating it not recover the starting point?",
        "Velocity is the local slope of position against time. Signed area under the velocity curve gives a change in position. Add the initial position separately to get an absolute position.",
        (("Put the measurements in time order", "The simulated object falls downward, which we define as positive. Choose time in seconds and downward position in meters. If two positions were recorded at the same time, check whether they are repeats before averaging them. A slope needs a nonzero time difference."),
         ("Estimate a local velocity", "Open Differentiate. With evenly spaced readings, the middle velocity uses the positions immediately before and after that time. With uneven time steps, the three-point formula adjusts the weights. There is no neighbor beyond either end, so the endpoints use one-sided differences."),
         ("Recover the displacement", "Create the linked result. In Data, choose Process data again, then Cumulative integral. Keep time on X and velocity on Y. Each interval contributes its duration times the mean of the two endpoint velocities. Read the last row of the new table."),
         ("Check the units and the noise", "Meters divided by seconds give m/s, then multiplying by seconds returns meters. A fixed position error has more influence on a slope over a short interval. Try changing just the position at 0.3 s and see which velocities move.")),
        "At 0.3 s the velocity is (1.110 − 0.465) / (0.4 − 0.2) = 3.225 m/s. Integrating all eight velocity estimates gives 2.60875 m. Subtracting the first measured position from the last gives 2.814 − 0.200 = 2.614 m. The small difference comes from estimating slopes and areas from discrete samples.",
        ("Calling displacement total distance when velocity changes sign.", "Adding the initial position twice, or mistaking a faster sampling rate for a more precise derivative."),
        "Velocities calculated from eight simulated positions, including one-sided endpoint estimates",
        (("NumPy: gradient on nonuniform grids", "https://numpy.org/doc/stable/reference/generated/numpy.gradient.html"),
         ("SciPy: cumulative trapezoidal integration", "https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.cumulative_trapezoid.html")),
        ("free-fall-acceleration", "interpolating-measurements")),
    _activity("interpolating-measurements", "Read a value between measurements",
        "A thermometer logged at two and five minutes. Can you compare its readings to a second sensor at three minutes?",
        "Use interpolation only inside the measured interval. An interpolated temperature is an estimate, not another observation. Keep the original sampling times so you can see which estimates bridge a long gap.",
        (("Start with the straight segment", "Find the observations immediately before and after the target time. Divide the elapsed time since the first reading by the time between them. Apply that fraction to the measured change in temperature."),
         ("Choose the new time grid", "Open Interpolate and use Linear. The activity requests 19 positions including both endpoints, so the output runs from 0 to 18 minutes at one-minute intervals. With a second data logger, choose its numeric time column under New X positions instead."),
         ("Compare two assumptions", "Select Shape-preserving cubic to fit smoothly between neighboring temperatures without adding local overshoots to monotone data. Compare the estimate at minute three with the straight segment. A smoother line does not tell you what happened in a long gap.")),
        "At 2 min the temperature was 68 °C. At 5 min it was 56 °C. Minute 3 is one third of the way along, so the linear estimate is 68 + (56 − 68) / 3 = 64 °C. A value at 20 min would be an extrapolation; FigureCheck rejects it in this operation.",
        ("Counting all 19 positions as independent temperature measurements.", "Combining a time column in seconds with a target column in minutes."),
        "Six simulated temperature measurements and linear estimates at one-minute intervals",
        (("NumPy: piecewise linear interpolation", "https://numpy.org/doc/stable/reference/generated/numpy.interp.html"),
         ("SciPy: shape-preserving PCHIP", "https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.PchipInterpolator.html")),
        ("position-velocity-displacement", "linearizing-experimental-data")),
    _activity("baseline-correction-normalization", "Subtract a baseline before normalizing a spectrum",
        "Two spectra have different offsets and peak heights. What can you compare after scaling them?",
        "Subtract a defensible background to correct an additive offset. Divide by a scale to compare shape. Keep the original readings for any conclusion about absolute intensity or concentration.",
        (("Identify a blank region", "In the simulated spectrum there is no absorption band between 400 and 440 nm. Use the mean there as a constant background. In an experiment, verify that choice using a blank or independent knowledge of the spectrum. The lowest observed point may be noise."),
         ("Subtract before dividing", "Open Subtract baseline with the interval 400 to 440 nm. Create the linked table. Process that table with Normalize and select Divide by absolute peak. The resulting dimensionless curve preserves the sign of each corrected measurement."),
         ("Test the assumption", "Move the upper baseline limit to 520 nm and preview again. Part of the peak now enters the estimated background. If your background changes with wavelength, a single offset cannot correct it. Keep small negative residuals visible.")),
        "The three blank-region readings average (0.021 + 0.020 + 0.019) / 3 = 0.020. At 560 nm, 0.721 − 0.020 = 0.701. This is the corrected maximum. At 500 nm the normalized value is (0.220 − 0.020) / 0.701 ≈ 0.285. The absolute absorbance scale has now been removed.",
        ("Comparing concentrations from spectra scaled to their own peaks.", "Assuming a flat baseline without checking the blank."),
        "Simulated absorbance before and after subtraction of a constant baseline",
        (("IUPAC: Beer–Lambert law", "https://goldbook.iupac.org/terms/view/B00626"),
         ("scikit-learn: effect of min–max scaling and outliers", "https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.MinMaxScaler.html")),
        ("beer-lambert-calibration", "accuracy-vs-precision-random-systematic-error")),
    _activity("lomb-scargle-phase-folding", "Find a period in unevenly sampled data",
        "Can you see a repeating pattern when cloudy nights leave gaps in a light curve?",
        "A Lomb–Scargle periodogram compares sinusoidal models across frequencies at the actual observation times. A large peak identifies a candidate. Check that candidate by folding the measured brightness, not the power spectrum, over one cycle.",
        (("Choose a physical search range", "These 90 simulated flux measurements span roughly six weeks. Start with periods from 2 to 8 days. The program tests 1,000 equally spaced frequencies from 1/8 to 1/2 cycles per day. A fitted offset at every frequency accounts for the nonzero mean brightness."),
         ("Read the reciprocal", "The plot uses frequency, not period, on the horizontal axis. Inspect the Period column or read the strongest candidate in the preview. A peak right at a search boundary is a reason to revisit the limits. Adding grid points refines the search, not the duration of the record."),
         ("Fold the original data", "After creating the spectrum, choose Back to measurements. Select Process data, then Fold by period. Enter 3.695 for the period and 0 for the epoch. Phase is the fractional part of (time − epoch) / period. Each measurement keeps its brightness, but repeated cycles now share the horizontal axis."),
         ("Try to break the pattern", "Repeat with a period of 3.4 days. The observations disperse because the phase error builds over many cycles. Also try twice the candidate. Sampling aliases and multiple peaks per cycle can leave more than one plausible period.")),
        "The simulated input has a 3.7-day cycle plus noise. The highest power occurs near 0.27065 cycles per day, or 3.695 days. That difference is not an uncertainty estimate. This search does not calculate a false-alarm probability or establish that a real object varies periodically.",
        ("Folding the frequency and power columns instead of the original times and brightness.", "Interpreting normalized power as the probability that a signal is real."),
        "Lomb–Scargle power and the same simulated star observations folded at the candidate period",
        (("Astropy: frequency grids, aliases and false alarms", "https://docs.astropy.org/en/stable/timeseries/lombscargle.html"),
         ("SciPy: generalized Lomb–Scargle with floating mean", "https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.lombscargle.html")),
        ("cepheid-period-luminosity", "interpolating-measurements")),
    _activity("bootstrap-a-slope", "Bootstrap a slope without separating X and Y",
        "How much does the slope of a mass–length graph change if the measured specimens change?",
        "Resample complete observations, including both coordinates. Fit a line to each new sample and inspect the spread of the slopes. This pairs bootstrap assumes the measured units are independent and representative.",
        (("Define the sampling unit", "Each row represents one simulated piece of wire with length in centimeters and mass in grams. This example samples pieces with varying lengths. Repeated readings from one piece are not independent specimens. Fixed design points can call for a different resampling method."),
         ("Sample with replacement", "Open Bootstrap slope and intercept. In each draw, the program selects 12 complete rows with replacement and fits an ordinary line with an intercept. Some rows appear more than once; others are absent. A sample with no variation in X has no slope and is counted as invalid."),
         ("Interpret the spread", "The new table has a slope and intercept for each usable draw. Read their sample standard deviations and the central 95% percentile intervals in the preview. A cloud that leans downward means a larger fitted slope often goes with a smaller intercept. This is not a plot of wire mass.")),
        "Using 2,000 draws and seed 1741, the slope SD is about 0.00821 g/cm. The 2.5th and 97.5th percentiles are about 0.375 and 0.408 g/cm. Keep the seed to reproduce the run, then vary it to check simulation variability. More draws do not create more independent specimens.",
        ("Resampling length and mass separately, which destroys their association.", "Assuming this interval includes calibration bias or is exact with a small sample."),
        "Paired bootstrap estimates of wire mass per unit length and intercept from simulated measurements",
        (("SciPy: paired resampling and percentile intervals", "https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html"),),
        ("confidence-vs-prediction", "uncertainty-both-axes")),
    _activity("repeated-trials-by-column", "Combine repeated trials into one point per X",
        "You recorded three timings in separate columns. Which number becomes the point, and which becomes the error bar?",
        "Plot the mean time at each length. Use the sample SD to show the spread of timings, or the standard error of the mean (SEM) to describe the precision of the mean for independent trials. Label the bars explicitly.",
        (("Keep the quantities comparable", "Each column in this example is the time for ten complete pendulum swings in seconds. Use the length as X, Trial 1 as Y, and select the other two trial columns. Do not include a calculated average as another repeat."),
         ("Read the counts", "Repeated trials pools the selected readings at exactly equal X. Missing or nonnumeric readings do not count. A group with one reading has a mean but no sample SD or SEM. If all trials are in one Y column, leave the other trial columns unchecked."),
         ("Choose what the bars mean", "The linked plot starts with SEM when available. Change Y uncertainty to SD to show the spread instead. A shared stopwatch bias is not reduced by adding repeats. To plot the period of one swing, divide the mean time and its uncertainty by ten.")),
        "At 0.50 m the readings are 14.10, 14.20 and 14.30 s. Their mean is 14.20 s. The sample variance is (0.10² + 0 + 0.10²) / 2 = 0.0100 s². The SD is 0.10 s; the SEM is 0.10 / √3 ≈ 0.058 s. The corresponding period is 1.420 s with SEM about 0.0058 s.",
        ("Counting the ten swings in a single timing as ten independent trials.", "Mixing measurements of different quantities or rounding X until unrelated groups merge."),
        "Simulated trial times at seven lengths with the mean and one standard error at each length",
        (("SciPy: standard error of a mean", "https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.sem.html"),
         ("NIST: uncertainty budgets", "https://www.itl.nist.gov/div898/handbook/mpc/section5/mpc56.htm")),
        ("pendulum-gravity", "choosing-error-bars-sd-sem-confidence-interval")),
)


def _resistance_guide(slug, title, question, answer, sections, worked, mistake, sources):
    return ScienceGuide(
        slug=slug, title=title, category="Data analysis", description=question, answer=answer,
        sections=sections, example_title="A resistor measured at seven currents", example=worked,
        mistakes=(mistake, "Treating the simulated values in this activity as measurements of your own component."),
        practice_slug=slug, practice_label="Open the analysis", image=LABS["ohms-law-resistance"].image,
        image_alt="Voltage versus current in the simulated resistance experiment, with the ordinary fit",
        sources=sources, related=("ohms-law-resistance", "choosing-error-bars-sd-sem-confidence-interval"),
    )


RESEARCH_GUIDES = (
    _resistance_guide("confidence-vs-prediction", "Confidence band or prediction band?",
        "Does a new reading have to land inside the narrow shaded region?",
        "No. The confidence band estimates the mean response at a given X. A prediction band also includes the scatter of one future observation. Both are pointwise: 95% refers to the procedure at one X, not to the whole curve simultaneously.",
        (("Start with the question", "If you repeat a measurement many times at the same current, where is the average voltage likely to be? Choose the mean band. For the next individual voltage reading, use the prediction band. Neither is a substitute for instrument error bars."),
         ("Calculate the width", "For an ordinary line at the mean X, the standard error of the fitted mean is s/√n. A new measurement adds variance s², so its standard error is s√(1 + 1/n). Multiply by the two-sided t critical value for n − 2 degrees of freedom. Both intervals widen away from the center."),
         ("Check before using", "In Fit, open Interval bands. In this example both are enabled. The calculation assumes independent, normal, constant-variance residuals around a correct straight-line model. A future measurement with unknown individual uncertainty cannot be inferred from the weighted fit alone.")),
        "At 0.040 A the prediction is 1.8839 V. With residual standard deviation 0.01054 V, seven observations and t ≈ 2.571, the 95% mean interval has half-width 0.0102 V. The prediction half-width is 0.0290 V. In the editable graph, compare both bands near the ends of the line.",
        "Counting points outside a mean confidence band as outliers.",
        (("NIST: confidence intervals for the mean response", "https://www.itl.nist.gov/div898/handbook/pmd/section5/pmd511.htm"),
         ("NIST: prediction intervals", "https://www.itl.nist.gov/div898/handbook/pmd/section5/pmd512.htm"))),
    _resistance_guide("validation-rmse", "Compare models with validation RMSE",
        "If a cubic fits the observations more closely than a line, should you use it?",
        "Measure the error on observations omitted from the fit. A flexible model may reduce training error but increase validation error. Start with a model that makes physical sense and check why the more complex one helps.",
        (("How the five folds work", "In Fit, open Compare models. FigureCheck sorts the distinct X values and cycles them through five folds. Each fit omits one fold and predicts those rows. Each X value belongs to one fold, even when there are repeats. RMSE is the square root of the average squared error over all held-out observations."),
         ("Use the same response", "Compare the same included rows and Y units. Predictions are evaluated in the plotted Y units, so a log-log fit is converted back before scoring. AICc and BIC are only shown here for models fit on the original scale. Lower values favor fit after penalizing complexity."),
         ("When the comparison is misleading", "Nearby times can be dependent. Forecasting needs a time-ordered test. Several points from one specimen should also stay together. Grouping by X alone cannot identify those dependencies. Reserve an independent final test when reporting predictive performance.")),
        "Training RMSE falls from 0.00891 V for a line to 0.00844 V for a cubic. Validation RMSE rises from 0.01339 V to 0.02085 V. A straight line makes physical sense for a resistor at constant temperature. With only seven observations, the precise ranking is sensitive to individual points.",
        "Calling a model proven because one test split favored it.",
        (("Scikit-learn: cross-validation strategies", "https://scikit-learn.org/stable/modules/cross_validation.html"),
         ("Statsmodels: corrected AIC", "https://www.statsmodels.org/stable/generated/statsmodels.tools.eval_measures.aicc.html"))),
    _resistance_guide("uncertainty-both-axes", "What if X and Y both have uncertainty?",
        "Choose between limiting gradients, an orthogonal fit and Monte Carlo propagation.",
        "Limiting gradients ask which lines touch every measurement rectangle. Orthogonal regression estimates a line from uncertainty-scaled distances in both axes. Monte Carlo propagates an assumed error distribution. These answer different questions.",
        (("Set up the columns", "In Data, select Y error bars. Open X and asymmetric errors to add X errors. For asymmetric errors, enter positive distances, not coordinates. For 8.0 with endpoints 7.6 and 8.7, the lower column is 0.4 and the upper is 0.7."),
         ("Fit a line", "Select Linear, then Orthogonal in Fit. For a line of slope m, the squared residual is divided by σy² + m²σx². This assumes positive, symmetric, independent standard uncertainties. For negligible X noise use ordinary or Y-weighted regression as appropriate."),
         ("Try the simulation", "In Stats, open Monte Carlo uncertainty. FigureCheck draws independent standard normal deviates, multiplies negative draws by the lower error and positive draws by the upper error, and fits an ordinary line 1,000 times. This sign rule can shift the mean for asymmetric errors. It does not include shared calibration offsets.")),
        "With σx = 0.0004 A and σy = 0.018 V the orthogonal slope is 46.984 Ω. The simulated standard deviation of ordinary slopes is about 0.48 Ω. Treating the same magnitudes as hard limits instead gives slopes of 45.86 to 48.13 Ω. These are not interchangeable uncertainty estimates.",
        "Using asymmetric errors as though they were a single symmetric standard deviation.",
        (("SciPy: orthogonal distance regression", "https://docs.scipy.org/doc/scipy/reference/odr.html"),
         ("JCGM 101: propagation of distributions by Monte Carlo", "https://www.bipm.org/documents/20126/2071204/JCGM_101_2008_E.pdf"))),
    ScienceGuide(
        slug="custom-nonlinear-regression", title="How to fit a nonlinear equation with unknown coefficients",
        category="Data analysis",
        description="Estimate a capacitor’s time constant from voltage readings, with a bound on time and a test for an offset.",
        answer="Write the equation as a function of x and name the coefficients. In Fit, choose Custom regression. Enter a*exp(-x/tau)+c. Start near the measured voltage range and keep tau positive. FigureCheck minimizes the sum of squared residuals.",
        sections=(
            ("Choose a starting point", "Here voltage falls from about 5 V to 1.85 V in two seconds. If the final voltage is near zero, that is about one time constant. Try a = 5, tau = 2 and c = 0. Put 0.0001 in the Min field for tau to keep the model defined during the search. These are guesses, not measurements."),
            ("What does Fix do?", "If a separate calibration establishes that the voltage settles at zero, fix c at 0. Otherwise leave it free. A free offset and a long time constant can produce similar curves on a short time interval. Check the covariance and try different starts. If two answers look equally good, extend the measurement interval."),
            ("Weight the right quantity", "Leave Estimation on Ordinary for independent errors of similar size in volts. With a known standard uncertainty for each voltage, set the Y uncertainty column and choose Weighted. A row with half the standard uncertainty has four times the weight. This is a different error model from fitting a straight line to log voltage."),
            ("Check the result", "Open the raw voltage example below and select Show residuals. Look for runs of positive or negative errors. Try raising the starting tau to 8 s. Convergence from both starts is reassuring but it cannot prove the physical model or guarantee a global minimum."),
        ),
        example_title="What the offset tells you",
        example="The nine simulated readings give tau = 1.969 s, with an approximate 95% interval of 1.897 to 2.041 s. The fitted offset is 0.019 V with an interval from −0.060 to 0.098 V. This example does not clearly distinguish that offset from zero. Intervals use local linearization and independent, constant-variance Gaussian errors.",
        mistakes=("Letting the optimizer evaluate a zero time constant.", "Using a fixed coefficient just to shrink an interval.", "Interpreting an interval when a coefficient is stuck on its bound."),
        practice_slug="custom-nonlinear-regression", practice_label="Fit the voltage measurements",
        image=LABS["rc-discharge-time-constant"].image,
        image_alt="The same measurements in log voltage, for comparison with the nonlinear fit in volts",
        sources=(LABS["rc-discharge-time-constant"].source,
                 ("SciPy: nonlinear least squares", "https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.least_squares.html"),
                 ("SciPy: covariance and the effect of absolute uncertainties", "https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.curve_fit.html")),
        related=("rc-discharge-time-constant", "choosing-error-bars-sd-sem-confidence-interval"),
    ),
)


GUIDES = tuple(_lab_guide(lab) for lab in EXPERIMENTS) + PROCESSING_GUIDES + RESEARCH_GUIDES + GUIDES
_BY_SLUG = {guide.slug: guide for guide in GUIDES}


def science_guide_slugs() -> tuple[str, ...]:
    return tuple(guide.slug for guide in GUIDES)


def science_image_paths() -> dict[str, str]:
    return {guide.slug: f"/static/examples/{guide.image}" for guide in GUIDES}


def _header() -> str:
    return site_header()


def _footer() -> str:
    return f'<footer class="public-footer"><a href="/about">About and editorial standards</a><a href="/validation">Numerical validation</a><a href="/changelog">Changelog &amp; known issues</a><span>FigureCheck {escape(build_label())}</span></footer>'


def _modified_date() -> str:
    return f"{__build_timestamp__[0:4]}-{__build_timestamp__[4:6]}-{__build_timestamp__[6:8]}"


def render_science_index() -> bytes:
    categories: dict[str, list[ScienceGuide]] = {}
    for guide in GUIDES:
        categories.setdefault(guide.category, []).append(guide)
    sections = "".join(
        f'<section class="science-category"><div class="section-heading"><span class="eyebrow">{escape(category)}</span><span>{len(guides)} guides</span></div>'
        f'<div class="guide-grid">{"".join(_guide_card(guide) for guide in guides)}</div></section>'
        for category, guides in categories.items()
    )
    body = f"""
    <main class="public-shell subject-library">{site_header("science")}
      <div class="library-intro">
        <div><h1>Science guides</h1>
        <p>Explore a worked example, then try your own measurements.</p></div>
        <div class="library-finder" role="search">
          <label for="science-search" data-phone-icon="search" aria-label="Find a science guide"></label>
          <input id="science-search" type="search" placeholder="Search guides and labs" autocomplete="off" aria-label="Find a science guide">
        </div>
      </div>
      <div class="subject-content">
        <p class="search-status" id="science-search-status" aria-live="polite"></p>
        <div id="science-guide-list">{sections}</div>
      </div>
      <section class="editorial-note"><strong>How these guides are prepared</strong><p>FigureCheck explains established methods in plain language and links each guide to authoritative teaching or standards sources. Course and institutional conventions may differ.</p><a href="/about">Read our editorial standards</a></section>
      {_footer()}
    </main>"""
    return page(
        "Scientific Data Analysis and Measurement Guides | FigureCheck",
        body,
        description="Free science guides for uncertainty, error analysis, significant figures, experimental variables, statistics, graphs, and lab reports.",
        canonical_path="/science",
        image_path="/static/examples/scientific-scatter-plot-with-error-bars.png",
        og_type="website",
        structured_data={"@context": "https://schema.org", "@type": "CollectionPage", "name": "FigureCheck science guides", "url": "https://figurecheck.app/science", "description": "Evidence-aware guides to scientific measurement, data analysis, and communication."},
        lightweight=True,
    ).encode("utf-8")


def _guide_card(guide: ScienceGuide) -> str:
    terms = " ".join((guide.title, guide.description, guide.category, guide.answer[:180])).casefold()
    image = (f'<img loading="lazy" width="1200" height="672" src="/static/examples/{escape(guide.image, quote=True)}" alt="">'
             if guide.slug in LABS or guide.slug in PRACTICE else "")
    return f"""<article class="guide-card" data-guide-card data-search="{escape(terms, quote=True)}">
      {image}
      <span class="guide-category">{escape(guide.category)}</span><h2><a href="/science/{escape(guide.slug, quote=True)}">{escape(guide.title)}</a></h2>
      <p>{escape(guide.description)}</p><a class="text-link" href="/science/{escape(guide.slug, quote=True)}">Read guide</a>
    </article>"""


def _schema(guide: ScienceGuide) -> dict[str, object]:
    url = f"https://figurecheck.app/science/{guide.slug}"
    return {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "Article", "headline": guide.title, "description": guide.description, "url": url, "dateModified": _modified_date(), "author": {"@type": "Organization", "name": "FigureCheck", "url": "https://figurecheck.app/about"}, "publisher": {"@type": "Organization", "name": "FigureCheck", "url": "https://figurecheck.app/"}, "image": f"https://figurecheck.app/static/examples/{guide.image}", "isPartOf": {"@type": "CollectionPage", "name": "FigureCheck science guides", "url": "https://figurecheck.app/science"}},
            {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "FigureCheck", "item": "https://figurecheck.app/"}, {"@type": "ListItem", "position": 2, "name": "Science guides", "item": "https://figurecheck.app/science"}, {"@type": "ListItem", "position": 3, "name": guide.title, "item": url}]},
        ],
    }


def render_science_guide(slug: str) -> bytes | None:
    guide = _BY_SLUG.get(slug)
    if guide is None:
        return None
    sections = "".join(f"<section><h2>{escape(title)}</h2><p>{escape(text)}</p></section>" for title, text in guide.sections)
    mistakes = "".join(f"<li>{escape(item)}</li>" for item in guide.mistakes)
    sources = "".join(f'<li><a href="{escape(url, quote=True)}" rel="noopener noreferrer">{escape(label)}</a></li>' for label, url in guide.sources)
    related = "".join(_guide_card(_BY_SLUG[item]) for item in guide.related)
    lab = LABS.get(slug)
    measurements = ""
    if slug in PRACTICE:
        measurements = f"""<section class="lab-data"><div><h2>Reproduce the example</h2>
        <a download href="/examples/{slug}.csv" class="text-link">Download the simulated measurements (CSV)</a></div>
        <p>Try the calculation below to open the same data and settings. Preview the result before creating a linked table. The original readings stay editable.</p></section>"""
    if lab:
        measurements = f"""<section class="lab-data"><div><h2>Example measurements</h2>
        <a href="/tools/{slug}-calculator">Use calculator</a>
        <a download href="/examples/{slug}.csv" class="text-link">Download CSV</a></div>
        <p>Simulated data. The editable project keeps the input columns and any transformation formulas.</p>
        {lab_table(lab)}</section>"""
    body = f"""
    <main class="public-shell">{_header()}
      <div class="breadcrumbs"><a href="/science">Science guides</a> / {escape(guide.category)}</div>
      <article class="science-article">
        <header class="article-hero"><span class="eyebrow">{escape(guide.category)}</span><h1>{escape(guide.title)}</h1><p>{escape(guide.description)}</p>
          <div class="article-byline">FigureCheck &middot; <a href="#sources">Sources and methods</a> &middot; <a href="/about#ai-use">How we use AI</a></div>
        </header>
        <div class="answer-box"><strong>Short answer</strong><p>{escape(guide.answer)}</p></div>
        <figure class="science-figure"><img src="/static/examples/{escape(guide.image, quote=True)}" alt="{escape(guide.image_alt, quote=True)}" loading="eager"><figcaption>{escape(guide.image_alt)}. Example created with FigureCheck.</figcaption></figure>
        <div class="article-copy">{sections}{measurements}
          <section class="worked-example"><span class="eyebrow">Worked example</span><h2>{escape(guide.example_title)}</h2><p>{escape(guide.example)}</p></section>
          <section><h2>Common mistakes to avoid</h2><ul>{mistakes}</ul></section>
        </div>
        <section class="tutorial-cta"><div><strong>Try this in FigureCheck</strong><p class="note">Open an editable example and apply the idea to a real graph.</p></div><form method="post" action="/tutorial/start"><input type="hidden" name="slug" value="{escape(guide.practice_slug, quote=True)}"><button class="button primary" type="submit" data-analytics-event="science_try_example" data-analytics-label="{escape(guide.slug, quote=True)}">{escape(guide.practice_label)}</button></form></section>
        <section class="source-panel" id="sources"><h2>Sources and further reading</h2><p>These links support the scientific principles summarized above. Follow the reporting conventions required by your course or field.</p><ul>{sources}</ul></section>
        <section class="related-guides"><h2>Related science guides</h2><div class="guide-grid">{related}</div></section>
      </article>{_footer()}
    </main>"""
    return page(
        f"{guide.title} | FigureCheck",
        body,
        description=guide.description,
        canonical_path=f"/science/{guide.slug}",
        image_path=f"/static/examples/{guide.image}",
        structured_data=_schema(guide),
        lightweight=True,
    ).encode("utf-8")


def render_about_page() -> bytes:
    body = f"""
    <main class="public-shell">{_header()}
      <section class="public-hero"><span class="eyebrow">About FigureCheck</span><h1>Clearer scientific graphs and more honest analysis</h1><p>FigureCheck is a no-code plotting and analysis application designed to help people inspect data, communicate uncertainty, and make defensible figures.</p></section>
      <section class="editorial-note" id="ai-use">
        <h2>How FigureCheck uses AI</h2>
        <p><strong>Building FigureCheck.</strong> Moyuru Nakamori uses OpenAI&rsquo;s ChatGPT and Codex to help write and test code, draft science guides and worked examples, and produce tutorial videos. AI can make mistakes. Check the linked sources and calculations before relying on an example.</p>
        <p><strong>Ask AI is optional.</strong> When you send a request to OpenAI, it receives your message, relevant chat history and any files you attach. FigureCheck asks before sharing your current table and graph settings. Uncheck &ldquo;Share current table&rdquo; to stop sharing them in future requests. Review proposed edits before applying them, especially numbers read from an image.</p>
        <p><strong>Web graphs.</strong> With web search on, Sol and Astra can use OpenAI&rsquo;s Python tool to calculate results from public records, including public spreadsheets. Your current table is kept separate from this search. Check the sources, dates and counting method before using a result.</p>
        <p><strong>Plotting and calculations.</strong> You can graph data, fit curves and run statistical tests without sending your table to OpenAI. FigureCheck uses numerical methods for these results. Its machine-learning fit checks are estimates, not proof that a model is right or wrong.</p>
      </section>
      <div class="public-grid">
        <section class="public-card"><h2>Who builds FigureCheck?</h2><p>Moyuru Nakamori created FigureCheck for students who want to move from measurements to a finished plot without writing a script. The original desktop plotter grew into a web workspace with an editable table, model fitting, diagnostics, and Python export.</p><a href="/changelog">Development history and known issues</a></section>
        <section class="public-card"><h2>How do the numbers hold up?</h2><p>See the reference observations, numerical tolerances and results for this release, including where a check does not establish accuracy.</p><a href="/validation">View numerical checks</a></section>
        <section class="public-card"><h2>Editorial standards</h2><ul><li>Explain established methods in plain language without inventing certainty.</li><li>Use authoritative educational, institutional, and standards sources.</li><li>Separate what a method calculates from what a result scientifically proves.</li><li>Show assumptions, limitations, and common misuse alongside formulas.</li><li>Update the sitemap and page metadata when public guides are added.</li></ul></section>
        <aside class="public-card"><h2>Scope and limitations</h2><p>FigureCheck is an educational and analytical aid, not a substitute for expert review, laboratory protocols, course requirements, or journal guidance. Statistical output depends on data quality, study design, and model assumptions.</p></aside>
      </div>
      <section class="editorial-note" id="privacy">
        <h2>Where your data goes</h2>
        <p><strong>In the web editor.</strong> The server processes your table and figures, even as a guest. A private browser cookie connects your tabs to your workspace. A copied link alone cannot reopen it. Temporary work expires after two hours without activity or 24 hours in total, and can end sooner if the server restarts.</p>
        <p><strong>On your device.</strong> Saves remain in this browser profile after sign-out. Anyone using this profile may be able to open them. Use a separate profile on a shared computer. The Windows offline edition processes graphs locally. Connecting to AI and checking for updates are optional.</p>
        <p><strong>When signed in.</strong> Google sign-in enables private cloud saves through Supabase. Each project can include your full table, removed points, formulas, reference image, figures and history. Cloud limits are 8 MiB per save, 100 MiB and 200 saves per account, including recovery copies. Reaching a limit pauses cloud saving; it does not remove old projects.</p>
        <p><strong>Backups and removal.</strong> Download a .figurecheck file for an independent backup. A cloud copy is not a backup of a deleted save. In Saves, delete browser and cloud copies separately, including any recovery copies. Close a project before deleting its autosave to avoid creating it again. Clear chat separately in Ask AI. Clearing site data removes local saves and preferences, not cloud copies.</p>
        <p><strong>Online assistance.</strong> Sharing starts checked, but the first request that needs measurements asks for confirmation. Web search uses your question and search conversation, not your open table. For a comparison, OpenAI receives the approved table separately with web search turned off. Requests use OpenAI with response storage disabled; provider processing and retention rules still apply. Usage limits use hashed counters and timestamps for a rolling five-hour window. Entries over 24 hours old are cleared on the next reservation.</p>
        <p><strong>Site activity.</strong> Public pages use Google Analytics. The editor and sign-in callback do not load it. Hosting providers may retain request metadata. Problem reports go to the server log only when you send one. Keep private information out of reports and chat.</p>
      </section>
      <section class="editorial-note"><h2>Sources and responsibility</h2><p>FigureCheck is responsible for the material published here. Our guides link to references so you can check the methods, assumptions and limits for yourself. We do not claim credentials or endorsements that have not been independently established.</p></section>
      {_footer()}
    </main>"""
    return page(
        "About FigureCheck and Our Editorial Standards",
        body,
        description="Learn who builds FigureCheck, how AI assists development and science guides, what Ask AI shares with OpenAI, and how to check numerical results.",
        canonical_path="/about",
        og_type="website",
        structured_data={"@context": "https://schema.org", "@type": "AboutPage", "name": "About FigureCheck", "url": "https://figurecheck.app/about", "mainEntity": {"@type": "Organization", "name": "FigureCheck", "url": "https://figurecheck.app/"}},
        lightweight=True,
    ).encode("utf-8")
