# Contributing

Contributions are welcome. This is independent open-source research; there are no employers, sponsors, or clients directing the work.

## Scope of contributions

Priority areas:

- **Methodology extensions**: identifying additional FAERS fields that flag stimulated reporting
- **Cross-database extensions**: applying the filter approach to EudraVigilance, VigiBase, Japan JADER
- **Unit tests**: increasing coverage of `src/pipeline/` and `src/analysis/`
- **Documentation**: improving tutorials, FAQ, and methodology docs
- **Bug reports**: edge cases where the filter over- or under-applies

## How to contribute

1. Open a GitHub issue describing the change you want to make
2. Fork the repo, create a feature branch
3. Write code + tests
4. Run `pytest` locally
5. Submit a pull request referencing the issue

## What won't be merged

- Changes that conflate stimulated reporting with legitimate medical reporting
- Changes that reduce the specificity of the filter (i.e., remove non-litigated-drug reports)
- Commercial branding or paid-advertising links
- Changes that overstate the conclusions (e.g., claiming filter proves drug X is safe)

## Code style

- Python 3.10+
- Black + isort for formatting
- Type hints preferred but not required
- Docstrings for public functions

## Questions

Open a GitHub issue or email shizhigu97@gmail.com.
