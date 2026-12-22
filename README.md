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

- The parser is intentionally conservative and focuses on supported educational and engineering cases.
- Difference-equation solving currently targets linear constant-coefficient problems with explicit output-state initial conditions.
- Inverse Z-transform support is strongest for rational expressions decomposable into standard first-order and repeated-pole families.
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

