# Z-Transform Solver Studio

Z-Transform Solver Studio is a modular desktop application for Signals and Systems and DSP study, symbolic analysis, and engineering workflows. It combines forward and inverse Z-transform solving, ROC-aware reasoning, pole-zero visualization, difference-equation analysis, H(z) exploration, practice content, exports, and session persistence inside a polished PySide6 desktop interface.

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

## Folder Structure

```text
z_transform_studio/
├── main.py
├── requirements.txt
├── README.md
├── .gitignore
├── app/
├── ui/
├── core/
├── plotting/
├── export/
├── data/
├── assets/
├── utils/
└── tests/
```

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

## Screenshot Placeholders

- `assets/screenshots/main-window-placeholder.png`
- `assets/screenshots/solve-mode-placeholder.png`
- `assets/screenshots/hz-analysis-placeholder.png`
