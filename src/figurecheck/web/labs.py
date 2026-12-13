"""Reproducible teaching datasets. All observations here are illustrative, not research results."""
from dataclasses import dataclass
from functools import lru_cache
from html import escape
import json
import math
import re
from urllib.parse import parse_qs

import pandas as pd

from figurecheck.core.fitting import fit_curve
from figurecheck.core.formulas import evaluate_spreadsheet_formulas


@dataclass(frozen=True)
class Lab:
    slug: str
    topic: str
    title: str
    question: str
    columns: tuple[str, ...]
    rows: tuple[tuple[float, float], ...]
    formulas: tuple[str, ...]
    axes: tuple[int, int]
    relation: str
    setup: str
    interpretation: str
    challenge: str
    mistake: str
    source: tuple[str, str]
    result: str
    transform: str = "slope"
    unit: str = ""
    fit: str = "Linear"
    invert: bool = False

    @property
    def image(self):
        return f"lab-{self.slug}.png"

    @property
    def labels(self):
        return self.columns[self.axes[0]], self.columns[self.axes[1]]

    def frame(self, observations=None):
        observations = self.rows if observations is None else observations
        rows = [(*pair, *[f.format(n=n) for f in self.formulas]) for n, pair in enumerate(observations, 1)]
        calculated = evaluate_spreadsheet_formulas(pd.DataFrame(rows, columns=self.columns))
        return calculated.values.astype(float), {
            (str(i), self.columns[j]): expression for (i, j), expression in calculated.formulas.items()
        }

    def analyze(self, observations=None):
        frame, _ = self.frame(observations)
        x, y = self.labels
        if frame[x].nunique() < 3 or frame[y].nunique() < 2:
            raise ValueError("Use distinct X values and at least two different Y values.")
        fit = fit_curve(frame[x].to_numpy(), frame[y].to_numpy(), self.fit)
        if not fit or fit.r_squared is None:
            raise ValueError("These data do not support a fit.")
        m, c = fit.params[0], fit.params[-1]
        if self.transform in {"neg_inverse", "intercept_inverse", "gravity"}:
            denominator = c if self.transform == "intercept_inverse" else m
            if abs(denominator) < 1e-14:
                raise ValueError("The fitted denominator is zero. Check the trend before taking its reciprocal.")
        result = {
            "gravity": lambda: 4 * math.pi ** 2 / m,
            "acceleration": lambda: 2 * m,
            "neg_inverse": lambda: -1 / m,
            "activation": lambda: -8.314462618 * m / 1000,
            "intercept_inverse": lambda: 1 / c,
            "negative": lambda: -m,
            "slope": lambda: m,
        }[self.transform]()
        if not math.isfinite(result):
            raise ValueError("These values are outside the useful numerical range.")
        return fit, float(result)


def physics(volume, title, slug):
    return f"OpenStax University Physics {volume}: {title}", f"https://openstax.org/books/university-physics-volume-{volume}/pages/{slug}"


def chemistry(title, slug):
    return f"OpenStax Chemistry 2e: {title}", f"https://openstax.org/books/chemistry-2e/pages/{slug}"


EXPERIMENTS = (
    Lab("pendulum-gravity", "Mechanics", "Measuring gravity with a pendulum",
        "Why does plotting the period squared turn a curved trend into a straight line?",
        ("Length (m)", "Ten swings (s)", "Period (s)", "Period squared (s²)"),
        ((.2, 9.01), (.3, 10.94), (.4, 12.73), (.5, 14.15), (.6, 15.59), (.7, 16.82), (.8, 17.89), (.9, 19.06)),
        ("=B{n}/10", "=C{n}^2"), (0, 3), "T² = (4π²/g)L",
        "Use the pivot-to-center distance, not just the string length. Time ten full cycles and divide by ten before squaring. For small swings the restoring torque is nearly proportional to displacement.",
        "Read the slope in seconds squared per meter. Divide 4π² by that slope to estimate g. A nonzero intercept could indicate a length offset; it does not by itself identify the cause.",
        "Increase every length by 0.02 m. What changes more, the slope or the intercept? Try forcing the line through zero only after you predict the difference.",
        "Squaring the time for ten oscillations instead of the period makes the slope 100 times too large.",
        physics(1, "Pendulums", "15-4-pendulums"), "Gravity", "gravity", "m/s²"),
    Lab("hookes-law-spring-constant", "Mechanics", "Find a spring constant from a force graph",
        "What does the gradient of force against extension measure?",
        ("Extension (m)", "Applied force (N)"),
        ((0, .018), (.012, .32), (.025, .62), (.037, .95), (.05, 1.25), (.062, 1.58), (.075, 1.87)),
        (), (0, 1), "F = kx + c",
        "Subtract the unloaded length from each stretched length. Plot applied force at equilibrium against extension, using meters. Keep loading and unloading runs separate if the spring shows hysteresis.",
        "The slope in newtons per meter estimates stiffness. The spring's restoring force has the opposite sign to the applied force. Check whether a preload or a zero offset could explain c.",
        "Compare the slope with and without the largest load. Residuals that bend together near one end can indicate the end of the linear regime.",
        "Using length in centimeters while reporting N/m changes the scale by a factor of 100.",
        physics(1, "Simple harmonic motion", "15-1-simple-harmonic-motion"), "Spring constant", unit="N/m"),
    Lab("free-fall-acceleration", "Mechanics", "Read acceleration from a position–time graph",
        "How can a quadratic fit separate initial velocity from acceleration?",
        ("Time (s)", "Downward position (m)"),
        ((0, .2), (.1, .28), (.2, .465), (.3, .734), (.4, 1.11), (.5, 1.59), (.6, 2.16), (.7, 2.814)),
        (), (0, 1), "s = s₀ + v₀t + ½at²",
        "Choose a positive direction and keep the same origin for all positions. Fit a quadratic in elapsed time. With constant acceleration, the constant and linear terms account for starting position and velocity.",
        "Double the coefficient of t² to recover acceleration. This model assumes constant acceleration during the fitted interval. A systematic curve in the residuals can be evidence against that assumption.",
        "Shift every timestamp forward by 0.1 s and fit again. The time origin changes the reported starting velocity but should not change the acceleration.",
        "Reading the leading coefficient as the acceleration misses the factor of two.",
        physics(1, "Free fall", "3-5-free-fall"), "Acceleration", "acceleration", "m/s²", "Polynomial"),
    Lab("ohms-law-resistance", "Electricity & optics", "Measure resistance from a voltage–current graph",
        "Which way round should voltage and current go to get resistance directly?",
        ("Current (A)", "Voltage (V)"),
        ((.01, .478), (.02, .938), (.03, 1.423), (.04, 1.874), (.05, 2.362), (.06, 2.81), (.07, 3.302)),
        (), (0, 1), "V = RI + c",
        "Convert current to amperes and plot voltage on Y. Repeat readings at a stable temperature. An ohmic component should show one slope across the measured range.",
        "A volt per ampere is an ohm. The intercept estimates the offset at zero current, not another resistance. Compare residuals at the largest currents, where heating may matter.",
        "Put current on Y instead and fit again. The new slope measures conductance. With noisy data, the reciprocal need not match the original least-squares slope exactly.",
        "A line fit alone does not show that resistance stayed constant at every temperature.",
        physics(2, "Ohm's law", "9-4-ohms-law"), "Resistance", unit="Ω"),
    Lab("rc-discharge-time-constant", "Electricity & optics", "Estimate an RC discharge time constant",
        "Why does a straight line in log voltage reveal how fast a capacitor discharges?",
        ("Time (s)", "Voltage (V)", "ln(V / 1 V)"),
        ((0, 5.03), (.5, 3.91), (1, 3.01), (1.5, 2.37), (2, 1.85), (2.5, 1.41), (3, 1.12), (3.5, .854), (4, .68)),
        ("=LN(B{n})",), (0, 2), "ln(V / 1 V) = ln(V₀ / 1 V) − t/τ",
        "For an ideal discharging capacitor, τ = RC. Divide voltage by the reference unit before taking its natural logarithm. This example assumes the final voltage is zero and all readings are positive.",
        "The slope is −1/τ. After one time constant the voltage is about 37% of its initial value. Taking logs makes the smallest voltages especially sensitive to absolute instrument noise.",
        "Add 0.2 V to every reading and inspect the residuals. Compare with an exponential fit with a free offset on the original voltage scale.",
        "A nonzero final voltage must be modeled or removed before applying the simple log transform.",
        physics(2, "RC circuits", "10-5-rc-circuits"), "Time constant", "neg_inverse", "s"),
    Lab("thin-lens-focal-length", "Electricity & optics", "Find focal length with a reciprocal plot",
        "Where does the focal length appear on a graph of inverse distances?",
        ("Object distance (m)", "Image distance (m)", "1/object (1/m)", "1/image (1/m)"),
        ((.16, .269), (.18, .224), (.2, .202), (.25, .167), (.3, .149), (.4, .134), (.5, .125)),
        ("=1/A{n}", "=1/B{n}"), (2, 3), "1/dᵢ = 1/f − 1/dₒ",
        "For a thin converging lens and a real image, use positive object and image distances measured from the lens. Plot their reciprocals in inverse meters.",
        "The model predicts a slope of −1. The intercept is optical power in inverse meters, so take its reciprocal to obtain f in meters. Both distances can have substantial uncertainty.",
        "Perturb the closest object distance by 2 mm. Compare the shift after reciprocation with the same perturbation at the far end.",
        "Applying the positive-distance convention to a virtual image reverses the physical interpretation.",
        physics(3, "Thin lenses", "2-4-thin-lenses"), "Focal length", "intercept_inverse", "m"),
    Lab("arrhenius-activation-energy", "Chemistry", "Activation energy from an Arrhenius plot",
        "How do you turn a negative slope into a positive activation energy?",
        ("Temperature (K)", "Rate constant (1/s)", "1/T (1/K)", "ln(k / 1 s⁻¹)"),
        ((288, .0125), (293, .0183), (298, .0258), (303, .0369), (308, .0504), (313, .0691), (318, .0947)),
        ("=1/A{n}", "=LN(B{n})"), (2, 3), "ln k = ln A − Eₐ/(RT)",
        "Convert temperatures to kelvin before taking reciprocals. This example uses a first-order rate constant expressed in inverse seconds. Its natural log is plotted against 1/T.",
        "Multiply the slope in kelvin by −8.31446 J mol⁻¹ K⁻¹ and divide by 1,000 for kJ/mol. A bend can suggest a change in mechanism or a temperature-dependent prefactor; it does not establish either.",
        "Compare LN with LOG10 in the spreadsheet. A base-10 slope needs an extra factor of ln(10) in the energy calculation.",
        "If the axis is 1000/T, multiply its slope by 1,000 before using the ordinary 1/T formula.",
        chemistry("Collision theory", "12-5-collision-theory"), "Activation energy", "activation", "kJ/mol"),
    Lab("first-order-rate-constant", "Chemistry", "Test a first-order rate law",
        "What does a straight line in log concentration say about reaction order?",
        ("Time (s)", "Concentration (mol/L)", "ln(c / 1 mol L⁻¹)"),
        ((0, .500), (20, .374), (40, .269), (60, .205), (80, .152), (100, .113), (120, .082)),
        ("=LN(B{n})",), (0, 2), "ln c = ln c₀ − kt",
        "Use positive concentrations of a reactant. With a first-order decay at constant conditions, each equal time interval removes the same fraction rather than the same amount.",
        "The negative slope estimates k. Half-life is ln(2)/k, so two half-lives leave one quarter of the starting concentration. Inspect the last few observations for detection limits.",
        "Predict the time to reach 0.125 mol/L from 0.5 mol/L and compare with the measurements on either side.",
        "Do not rank zero-, first- and second-order fits by R² on different response scales. Compare predictions on one common scale.",
        chemistry("Integrated rate laws", "12-4-integrated-rate-laws"), "Rate constant", "negative", "s⁻¹"),
    Lab("beer-lambert-calibration", "Chemistry", "Build a Beer–Lambert calibration curve",
        "How do you use absorbance to estimate an unknown concentration?",
        ("Concentration (mmol/L)", "Absorbance"),
        ((0, .011), (.1, .132), (.2, .246), (.3, .373), (.4, .496), (.5, .608), (.6, .735)),
        (), (0, 1), "A = εℓc + b",
        "Measure standards with the same optical path length, solvent and wavelength. Plot absorbance against known concentration. A blank helps check the baseline; it does not guarantee a zero intercept.",
        "For absorbance A, solve c = (A − b)/m. An absorbance of 0.40 falls between the 0.3 and 0.4 mmol/L standards. The slope depends on both the units of concentration and the cell length.",
        "Change the final absorbance from 0.735 to 0.60. Inspect the high-concentration residuals before using the line to estimate the unknown.",
        "A result outside the standard range is an extrapolation. A high R² does not validate that extension.",
        ("IUPAC Gold Book: Beer–Lambert law", "https://goldbook.iupac.org/terms/view/B00626"), "Sensitivity", unit="L/mmol"),
    Lab("boyles-law-pressure-volume", "Chemistry", "Graph Boyle's law using inverse volume",
        "How should you plot pressure to test an inverse relationship?",
        ("Volume (mL)", "Absolute pressure (kPa)", "1/Volume (1/mL)"),
        ((20, 150.1), (24, 125.6), (28, 106.9), (32, 93.4), (36, 83.9), (40, 74.6), (44, 68.5), (48, 62.1)),
        ("=1/A{n}",), (2, 1), "P = (nRT)(1/V)",
        "Use absolute pressure, a fixed quantity of gas and approximately constant temperature. Wait for thermal equilibrium. A plot against volume curves, but a plot against inverse volume should be straight.",
        "The gradient represents nRT in the plotted pressure–volume units. A kilopascal milliliter is a millijoule. Check the intercept before assuming the pressure calibration is correct.",
        "Add 3 mL to every measured volume to represent tubing. How do the residuals change when this extra volume is included?",
        "Using gauge pressure without accounting for the reference pressure shifts the intercept.",
        chemistry("Pressure and volume", "9-2-relating-pressure-volume-amount-and-temperature-the-ideal-gas-law"),
        "Pressure × volume", unit="kPa mL"),
    Lab("kepler-third-law", "Astronomy", "Test Kepler's third law with a log plot",
        "How can the slope reveal the exponent in a power law?",
        ("Semimajor axis (au)", "Period (yr)", "log₁₀(a / au)", "log₁₀(P / yr)"),
        ((.41, .264), (.67, .541), (.98, .974), (1.4, 1.65), (2.2, 3.29), (3.3, 5.94), (5.1, 11.53)),
        ("=LOG10(A{n})", "=LOG10(B{n})"), (2, 3), "log P = 1.5 log a + c",
        "For lightweight bodies orbiting the same central mass, P² is proportional to a³. Take the same log base on both axes. These are synthetic orbits, not a catalog of planets.",
        "The slope estimates the exponent in P proportional to a raised to that power. The predicted value is 3/2. An intercept change can reflect units or central mass.",
        "Multiply all periods by 12 to convert years to months. Predict which coefficient changes and update the unit label too.",
        "A log axis alone changes the display. It does not necessarily fit the logarithms.",
        physics(1, "Kepler's laws", "13-5-keplers-laws-of-planetary-motion"), "Period exponent"),
    Lab("cepheid-period-luminosity", "Astronomy", "Plot the Cepheid period–luminosity relation",
        "Why can a negative slope mean that longer-period stars are brighter?",
        ("Period (days)", "Absolute magnitude (mag)", "log₁₀(P / day)"),
        ((2.2, -2.44), (3, -2.65), (4.1, -3.17), (5.5, -3.31), (7.2, -3.84), (10, -4.09), (14, -4.62), (21, -5.00), (32, -5.66)),
        ("=LOG10(A{n})",), (2, 1), "M = a log₁₀(P / day) + b",
        "Use periods in days and absolute magnitudes in one passband. Inverting the magnitude axis places brighter stars higher. It changes the display, not the numerical slope. These synthetic stars illustrate the method, not a distance calibration.",
        "A tenfold period increase changes the fitted magnitude by a. A change of −2.5 magnitudes corresponds to ten times the flux at equal distance. An observed apparent magnitude also depends on distance and extinction.",
        "Find the fitted magnitude at ten days using x = 1. Compare it with the ten-day point and interpret the residual in magnitudes.",
        "Mixing different Cepheid populations or filters can give a misleading slope. Do not use this synthetic calibration for astronomical distances.",
        ("OpenStax Astronomy 2e: Variable stars", "https://openstax.org/books/astronomy-2e/pages/19-3-variable-stars-one-key-to-cosmic-distances"),
        "Slope", unit="mag per decade", invert=True),
)

LABS = {lab.slug: lab for lab in EXPERIMENTS}


PRACTICE = {
    "position-velocity-displacement": ("derivative", "Velocity from position"),
    "interpolating-measurements": ("interpolate", "Reconstruct a cooling curve"),
    "baseline-correction-normalization": ("baseline", "Signal above a blank"),
    "lomb-scargle-phase-folding": ("periodogram", "A variable star with gaps in the record"),
    "bootstrap-a-slope": ("bootstrap", "Slope uncertainty from paired resampling"),
    "repeated-trials-by-column": ("repeats", "Three timings at each pendulum length"),
}


def practice_frame(slug):
    op, _ = PRACTICE[slug]
    if op == "repeats":
        return pd.DataFrame({
            "Length (m)": [.2, .3, .4, .5, .6, .7, .8],
            "Trial 1 (s)": [9.02, 10.94, 12.72, 14.1, 15.61, 16.74, 17.98],
            "Trial 2 (s)": [8.89, 10.99, 12.68, 14.2, 15.48, 16.86, 17.91],
            "Trial 3 (s)": [8.97, 11.07, 12.63, 14.3, 15.51, 16.82, 17.89],
        })
    if op == "interpolate":
        return pd.DataFrame({"Time (min)": [0, 2, 5, 9, 14, 18],
                             "Temperature (°C)": [78, 68, 56, 45, 36, 31]})
    if op == "periodogram":
        import numpy as np
        rng = np.random.default_rng(219)
        t = np.round(np.sort(rng.uniform(0, 44, 90)), 5)
        y = 1 + .035 * np.sin(2*np.pi*t/3.7) + rng.normal(0, .006, len(t))
        return pd.DataFrame({"Time (days)": t, "Relative flux": y.round(6)})
    if op == "baseline":
        return pd.DataFrame({"Wavelength (nm)": list(range(400, 701, 20)),
                             "Absorbance": [.021, .020, .019, .041, .093, .22, .397, .62,
                                             .721, .665, .479, .288, .131, .069, .029, .021]})
    if op == "bootstrap":
        return pd.DataFrame({"Length (cm)": [12, 18, 21, 29, 31, 34, 41, 47, 50, 61, 62, 68],
                             "Mass (g)": [5.1, 6.8, 8.2, 11.4, 11.5, 13.9, 16.1, 17.8, 20.5, 23.1, 24.6, 26.9]})
    return LABS["free-fall-acceleration"].frame()[0]


def practice_recipe(slug):
    op, _ = PRACTICE[slug]
    cols = practice_frame(slug).columns
    options = {"periodogram": {"min_period": "2", "max_period": "8", "count": "1000"},
               "baseline": {"from": "400", "to": "440", "method": "range"},
               "repeats": {"trials": list(cols[2:])},
               "interpolate": {"method": "linear", "count": "19"},
               "bootstrap": {"count": "2000", "seed": "1741"}}
    return {"op": op, "x": cols[0], "y": cols[1], **options.get(op, {})}


def analysis_example(slug):
    if slug in PRACTICE:
        frame = practice_frame(slug)
        x, y = frame.columns[:2]
        return frame, {}, {"x_col": x, "y_col": y, "x_label": x, "y_label": y, "workspace": "figure",
                           "fit_model": "Linear" if PRACTICE[slug][0] == "bootstrap" else "None",
                           "title": PRACTICE[slug][1], "active_tab": "data", "practice_operation": slug}
    if slug in {"confidence-vs-prediction", "validation-rmse", "uncertainty-both-axes"}:
        frame, formulas, settings = example_sheet(LABS["ohms-law-resistance"])
        settings["title"] = "Voltage versus current"
        if slug == "confidence-vs-prediction":
            settings.update(confidence_band="1", prediction_band="1")
        if slug == "validation-rmse":
            settings.update(fit_model="None", comparison_models=["Linear", "Quadratic", "Cubic"],
                            compare_show_lines="1", compare_show_residuals="1")
        if slug == "uncertainty-both-axes":
            frame["Current error (A)"] = .0004
            frame["Voltage error (V)"] = .018
            settings.update(xerr_col="Current error (A)", yerr_col="Voltage error (V)",
                            graph_type="Error bar", regression_method="Orthogonal",
                            simulate_measurements="1", active_tab="stats")
        return frame, formulas, settings
    if slug == "custom-nonlinear-regression":
        lab = LABS["rc-discharge-time-constant"]
        frame, formulas, settings = example_sheet(lab)
        settings.update(y_col=lab.columns[1], y_label=lab.columns[1], title="Voltage during discharge",
                        fit_model="Custom regression", custom_regression=json.dumps({
                            "expression": "a*exp(-x/tau)+c",
                            "parameters": {"a": {"start": 5}, "tau": {"start": 2, "min": .0001}, "c": {"start": 0}},
                        }))
        return frame, formulas, settings
    return None


@lru_cache(maxsize=len(LABS) + len(PRACTICE))
def lab_csv(slug):
    source = practice_frame(slug) if slug in PRACTICE else LABS[slug].frame()[0]
    return source.to_csv(index=False, float_format="%.15g").encode("utf-8-sig")


def measurements(lab, raw):
    """Read a pasted two-column numeric table, never a spreadsheet expression."""
    if len(raw) > 16000 or len(raw.splitlines()) > 1000:
        raise ValueError("Use up to 200 rows here. Larger files can be imported in the app.")
    rows = []
    positive = {
        "pendulum-gravity": (0, 1), "rc-discharge-time-constant": (1,),
        "arrhenius-activation-energy": (0, 1), "first-order-rate-constant": (1,),
        "boyles-law-pressure-volume": (0, 1), "kepler-third-law": (0, 1),
        "cepheid-period-luminosity": (0,),
    }.get(lab.slug, ())
    for number, line in enumerate(raw.splitlines(), 1):
        if not line.strip():
            continue
        tokens = re.split(r"\s*[,;\t]\s*|\s+", line.strip())
        try:
            if len(tokens) != 2:
                raise ValueError
            values = tuple(float(t) for t in tokens)
            if any(not math.isfinite(v) or abs(v) > 1e50 for v in values):
                raise ValueError
        except ValueError:
            raise ValueError(f"Row {number}: enter two finite numbers, without headings or units.") from None
        for i in positive:
            if values[i] <= 0:
                raise ValueError(f"Row {number}: {lab.columns[i]} must be positive.")
        if lab.slug == "thin-lens-focal-length" and 0 in values:
            raise ValueError(f"Row {number}: both distances must be nonzero.")
        rows.append(values)
    if not 3 <= len(rows) <= 200:
        raise ValueError("Enter 3 to 200 pairs of numbers.")
    return rows


def calculate_lab(body):
    try:
        if len(body) > 50000:
            raise ValueError("This table is too large for a quick calculation.")
        fields = parse_qs(body.decode("utf-8"), max_num_fields=5)
        lab = LABS[fields["slug"][0]]
        pairs = measurements(lab, fields.get("measurements", [""])[0])
        fit, result = lab.analyze(pairs)
        output = {"value": f"{result:.7g} {lab.unit}".strip(), "equation": fit.copy_text,
                  "r2": f"{fit.r_squared:.7g}", "n": len(pairs)}
    except ValueError as exc:
        output = {"error": str(exc)}
    except (KeyError, ArithmeticError):
        output = {"error": "Check the measurements and units before calculating."}
    return json.dumps(output, allow_nan=False).encode()


def example_sheet(lab, pairs=None):
    frame, formulas = lab.frame(pairs)
    x, y = lab.labels
    settings = {"workspace": "figure", "active_tab": "fit", "x_col": x, "y_col": y, "x_label": x,
                "y_label": y, "title": lab.title, "fit_model": lab.fit, "degree": "2",
                "graph_type": "Scatter", "show_residuals": "1", "yerr_col": "", "group_col": ""}
    if lab.invert:
        settings["invert_y_axis"] = "1"
    return frame, formulas, settings


def lab_table(lab):
    headers = "".join(f"<th>{escape(c)}</th>" for c in lab.columns)
    frame, _ = lab.frame()
    rows = "".join("<tr>" + "".join(f"<td>{x:.6g}</td>" for x in row) + "</tr>" for row in frame.values)
    return f'<div class="report-table" tabindex="0" role="region" aria-label="Example data"><table><thead><tr>{headers}</tr></thead><tbody>{rows}</tbody></table></div>'
