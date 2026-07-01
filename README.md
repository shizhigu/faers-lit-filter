<div align="center">

# FAERS Litigation-Reporting Filter

**A two-field filter that removes law-firm-sourced reports from FDA FAERS before disproportionality analysis, so that litigation cascades are not counted as independent safety signal.**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.19603989.svg)](https://doi.org/10.5281/zenodo.19603989)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Tests and Build](https://github.com/shizhigu/faers-lit-filter/actions/workflows/test.yml/badge.svg)](https://github.com/shizhigu/faers-lit-filter/actions/workflows/test.yml)

</div>

---

## What it is

FAERS disproportionality analysis (PRR, ROR, IC025) is a standard pharmacovigilance method. When a drug enters multidistrict litigation (MDL), plaintiff law firms submit large batches of adverse-event reports, and those reports then show up in FAERS as elevated signal. Published analyses routinely cite that elevated PRR as evidence of harm, which double-counts the same litigation event as independent medical evidence.

FAERS already carries two fields that flag this. This repository uses both as a preprocessing filter:

```python
# a report is litigation-sourced if either field is set
stimulated = (rpsr_cod == "LIT") | (occp_cod == "LW")
```

- `occp_cod == "LW"` in DEMO: the reporter's occupation is lawyer (the larger channel).
- `rpsr_cod == "LIT"` in RPSR: the report source is litigation/solicited literature.

The two criteria have near-zero overlap, so they capture two distinct submission paths. Across FAERS 2015 Q1 to 2025 Q4 the filter flags 530,165 primaryids (about 3.5% of the deduplicated case set): 524,456 from `LW` and 5,709 from `LIT`.

The point of the paper is implementation, not a new concept. Stimulated reporting has been discussed for decades; the fields have been public since FAERS launched. What this does is apply them systematically, measure the per-drug impact, and check that the filter does not damage analyses of drugs without litigation.

## Results reported in the paper

Signal counts before and after the filter, for drugs in active JPML dockets (March 2026 reference):

| Drug | Reaction | n raw | n filtered | Drop |
|------|----------|-------|-----------|------|
| Medroxyprogesterone | Meningioma | 1,676 | 86 | 94.9% |
| Tenofovir Disoproxil | Bone Density Decreased | 5,329 | 20 | 99.6% |
| Tenofovir Disoproxil | Chronic Kidney Disease | 3,951 | 45 | 98.9% |
| Risperidone | Gynaecomastia | 2,829 | 703 | 75.2% |
| Pentosan Polysulfate | Maculopathy | 658 | 166 | 74.8% |
| Acetaminophen | Autism Spectrum Disorder | 2,136 | 1,387 | 35.1% |

For drugs without active litigation the same filter barely moves the counts: the median drop across 100 non-litigated controls is 0.2% (IQR 0.0 to 1.1%), and Palbociclib + second primary malignancy drops 0.0%. That specificity is the main evidence the filter is targeted rather than indiscriminate. Mann-Whitney U on the drop distributions, litigated (n=46) vs non-litigated (n=100): p < 0.001.

The filter does not claim any drug is safe. It separates litigation-cascade inflow from independent medical reporting; residual post-filter signal is still real and should be judged on its own terms.

## Repository layout

- `src/pipeline/`: FAERS parsing, caseid deduplication, drug normalization, PRR computation (`core_pipeline.py`) and the two-field filter (`stimulated_filter.py`).
- `src/analysis/`: JPML MDL cross-reference, per-quarter trajectories, scoring, ClinicalTrials audit.
- `src/plotting/`: figure generation.
- `paper/`: LaTeX source and compiled PDF of the preprint, plus four figures.
- `docs/`: methodology, data sources, and an FAQ that covers the design decisions.
- `examples/`: two small scripts (reproduce Figure 2, apply the filter to one drug).
- `tests/`: unit tests for the PRR math, filter set logic, drug normalization, and the trials audit helpers.

## Data and reproduction

All inputs are public: FAERS quarterly ASCII extracts and the JPML pending-MDL list. No API keys, no paid data. See `docs/DATA_SOURCES.md` for URLs and file formats.

```bash
git clone https://github.com/shizhigu/faers-lit-filter
cd faers-lit-filter
pip install -e ".[dev]"
pytest tests/                       # runs without any FAERS download

# pipeline (after downloading FAERS ASCII files):
python -m src.pipeline.core_pipeline        # dedup, normalize, PRR
python -m src.pipeline.stimulated_filter    # apply the two-field filter
python -m src.analysis.mdl_classify         # cross-reference JPML
python -m src.plotting.make_figures         # regenerate figures
```

Note that this is research code released alongside the preprint, not a packaged tool. The pipeline modules currently hard-code input and output paths (`DATA_DIR` / `OUT_DIR` near the top of each file) to the author's local machine, so running end to end on your own data means editing those constants first. The bundled `scripts/download_faers.sh` fetches the 2023 to 2024 quarters; the full paper covers 2015 to 2025. The unit tests are self-contained and do not need any of this.

## Limitations

- The filter only catches these two fields. Consumer reports filed through law-firm websites without the `LW` or `LIT` flag, advocacy-group campaigns, and social-media reporting waves are not caught. The 3.5% figure is a floor.
- No gold standard. There is no public roster of "this report came from a plaintiff firm," so validation rests on the filter's specificity and its alignment with JPML status, not on labeled ground truth.
- Filter effect tracks active plaintiff-firm submission, not whether an MDL exists. Once an MDL ages or closes, reports migrate to non-lawyer channels and the measured drop shrinks: finasteride + erectile dysfunction (MDL filed 2011) drops only 0.2%, and acetaminophen + autism drops 35.1%, both well below the 87% median for active cascades.
- Non-US databases (EudraVigilance, VigiBase) have different fields and would need their own equivalents.

## Citation

```bibtex
@misc{faers_litigation_filter_2026,
  author    = {Shizhi Gu},
  title     = {FAERS Litigation-Reporting Filter: A Two-Field Correction for Disproportionality Analysis},
  year      = {2026},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.19603989},
  url       = {https://doi.org/10.5281/zenodo.19603989}
}
```

See `CITATION.cff` and `paper/main.tex` for the full preprint.

## License

Code: MIT (`LICENSE`). Documentation and paper: CC-BY-4.0. The primaryid blacklist derives from FDA public data.

Contact: Shizhi Gu, via GitHub issues or shizhigu97@gmail.com.
