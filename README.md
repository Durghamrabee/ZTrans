# Z-Transform Solver Studio

**Python · SymPy · PySide6 · Matplotlib** · [Installation](#installation) · [Worked solutions](#worked-solutions) · [Tests](#tests)

This desktop application solves forward and inverse Z-transforms, explains each step and plots the result. It also covers difference equations, transfer functions and numerical consistency checks.

## One expression, two sequences

In **Inverse**, enter `z/(z-1/2)`. Solve it once with `|z| > 1/2` and once with `|z| < 1/2`. The region of convergence (ROC) determines which sequence the expression represents.

<p align="center"><img src="docs/poles.png" width="475" alt="Zero at the origin and pole at one half on the real axis"></p>

The green circle marks a zero at the origin and the red cross marks the pole at 0.5. These locations stay the same for both solutions. The dashed circle has radius one.

### 1. Outside the pole radius

| Region of convergence | Time sequence |
| --- | --- |
| ![Shaded region outside radius one half](docs/roc-right.png) | ![Right-sided sequence beginning at one and halving each sample](docs/right.png) |

For `|z| > 1/2`, the solution is `(1/2)^n * u[n]`. It vanishes for negative indices. Starting at **n = 0**, the samples are 1, 0.5, 0.25 and 0.125. The shaded region extends beyond the plot and includes the unit circle.

### 2. Inside the pole radius

| Region of convergence | Time sequence |
| --- | --- |
| ![Shaded disk inside radius one half](docs/roc-left.png) | ![Left-sided sequence ending at minus two at index minus one](docs/left.png) |

For `|z| < 1/2`, the solution is `-(1/2)^n * u[-n-1]`. At **n = −3, −2, −1**, the samples are −8, −4 and −2. The sequence vanishes from n = 0 onward. The unit circle lies outside this ROC.

The [inverse solver](core/inverse_solver.py) produced both expressions. The [sequence generator](core/sequence_generator.py) evaluated each one from n = −4 through 7. The figures use the project's [plotting modules](plotting/). See the [inverse tests](tests/test_inverse_solver.py) for the symbolic cases.

## Features

- Forward Z-transform solving with signal recognition and pair lookup
- Inverse Z-transform solving with ROC-sensitive answers and partial fractions
- ROC analysis and z-plane visualization
- Textbook-style derivation modes: result-only, exam steps, and book derivation
- Pole-zero, ROC, sequence, frequency-response, impulse-response, and step-response plots
- Difference equation solving with unilateral Z-transform handling of initial conditions
- H(z) / transfer-function analysis with causality and stability discussion
- Verification helpers for symbolic and numeric consistency checks
- Standard-pairs browser, examples library, and practice mode
- Session save/load, history, favorites, notes, and export to PDF / LaTeX / Markdown
- Localization-ready UI string management and theme switching

## Installation

1. Install Python 3.11 or later.
2. Create and activate a virtual environment.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

## Run

```bash
python main.py
```

## Architecture Summary

The codebase is split into distinct layers:

- `app/`: startup, configuration, settings, theming, localization, and shared app state
- `core/`: math parsing, signal recognition, solving, derivation, verification, and persistence
- `ui/`: PySide6 window, pages, dialogs, widgets, and QSS styling
- `plotting/`: Matplotlib-based engineering visualizations
- `export/`: PDF, Markdown, LaTeX, and image export helpers
- `data/`: transform pairs, derivation templates, examples, practice sets, and UI strings
- `tests/`: unit tests for the symbolic engines

## Worked solutions

Select the derivation style before solving. The forward, inverse, difference-equation
and H(z) pages open in **Exam Steps**. **Learn** opens in **Book Derivation**.

| Mode | What appears |
| --- | --- |
| Result Only | Opens Final Answer and hides the Steps tab. |
| Exam Steps | Shows the substitutions, simplification and relevant convergence region. |
| Book Derivation | Explains the rules, intermediate equations and additional checks. |

Try a ramp or a polynomial-weighted exponential to see each differentiation.
For a convolution of two unit-amplitude causal exponentials, Book Derivation also
shows a direct finite sum alongside the inverse of the transform product.
For a recurrence, set a nonzero initial condition to see the history terms and a
direct check of the first output sample. With no inverse ROC, the displayed steps
explain the selected case and Alternatives lists the other possible sequences.

The UI and exported PDF, Markdown and LaTeX use the same solver-generated steps.
The copied LaTeX is a fragment for a document with amsmath, amssymb and graphicx.
The report falls back to plain text for equations that Matplotlib cannot draw.

## Transform properties

Choose **Forward** or open a worked example from **Examples**. Use explicit multiplication.

| Input | Operation |
| --- | --- |
| `2*u[n] + 3*delta[n-2]` | Linearity and a delayed impulse |
| `shift((1/2)^n*u[n], 2)` | Delay the entire sequence by two samples. Use -2 to advance it. |
| `reverse((1/2)^n*u[n])` | Time reversal with the reciprocal ROC |
| `conv(u[n], u[n])` | Convolution. Final Answer includes the time sequence and its transform. |
| `n^3*(1/2)^n*u[n]` | Apply the operator -z d/dz three times |
| `u[n]-u[n-4]` | Finite pulse with pole cancellation |

**Inverse** supports repeated linear poles. Try `z/(z-1/2)^4` with `|z| > 1/2`.
The **Notes** tab gives causal initial and final values where applicable. The final value
is withheld unless all remaining poles of (1 - 1/z) X(z) are strictly inside the unit circle.

**Verification** compares samples against numerical Laurent coefficients recovered
on a circle in the ROC at two quadrature resolutions. It checks a finite sample window,
not a proof of equality for all indices. Symbolic parameters or poor numerical conditioning
can make the check inconclusive. Convolution samples come from the inverse of the product.
The difference-equation solver checks the original recurrence at indices 0 through 10.

## Tests

Install the requirements, then run `python -m pytest -q` from the project root.
The Windows workflow runs the suite on Python 3.12 with Qt offscreen.

## Supported Signal Families

- `delta[n]`
- `delta[n-n0]`
- `u[n]`
- `n u[n]`
- `a^n u[n]`
- `n a^n u[n]`
- `a^n sin(b n) u[n]`
- `a^n cos(b n) u[n]`
- `-u[-n-1]`
- `-a^n u[-n-1]`
- `-n a^n u[-n-1]`
- selected two-sided annular ROC examples

## Known Limitations

- Use trusted local input. The expression parser uses SymPy. Each elementary infinite term needs a unit step, optionally shifted or reversed.
- Difference-equation solving currently targets linear constant-coefficient problems with causal inputs, integer delays and output-state initial conditions.
- Convolution requires a common ROC and a rational product that can be inverted. Specify numeric bases when the order of symbolic pole radii is unknown.
- Some advanced filters and arbitrary symbolic sequences may require future extensions to the recognizer and derivation engines.

## Future Roadmap

- Richer symbolic rule coverage and more two-sided sequence families
- Arabic localization pack and RTL layout tuning
- Enhanced interactive plot annotations
- Additional practice modes, analytics, and spaced repetition
- Improved MathJax / rich formula rendering via Qt WebEngine

[Engineering portfolio](https://github.com/Durghamrabee) · [FFT in DSP](https://github.com/Durghamrabee/FFT-IN-DSP)
