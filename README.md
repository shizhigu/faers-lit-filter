# FAERS Litigation-Reporting Filter

**A two-field correction method that removes 530,165 law-firm-sourced primary reports from FDA FAERS disproportionality analysis, reducing observed signals for drugs in active multidistrict litigation by 75–100%.**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.19603989.svg)](https://doi.org/10.5281/zenodo.19603989)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Data: FAERS 2015-2025](https://img.shields.io/badge/data-FAERS%202015--2025-green.svg)](https://fis.fda.gov/extensions/FPD-QDE-FAERS/)
[![Reproducible](https://img.shields.io/badge/reproducible-yes-brightgreen.svg)](https://github.com/shizhigu/faers-lit-filter#reproducibility)

---

## TL;DR

FDA Adverse Event Reporting System (FAERS) disproportionality analysis is a standard pharmacovigilance method. Published analyses of drugs in active multidistrict litigation (MDL) routinely report elevated Proportional Reporting Ratios (PRR) as evidence of drug-associated harm. This repository demonstrates that **75–100% of those signals disappear after removing 530,165 primary reports flagged in two existing FAERS fields (`rpsr_cod='LIT'` and `occp_cod='LW'`) that identify law-firm-sourced reporting**.

The two-field filter is computationally trivial, uses only publicly-available data, has near-zero false-positive impact on non-litigated drugs, and should be standard preprocessing in any FAERS disproportionality analysis. Current practice systematically over-counts litigation-cascade reports as independent safety evidence.

## What This Repository Contains

- [`src/`](./src) — Python analysis pipeline (`pipeline/`, `analysis/`, `plotting/`)
- [`paper/`](./paper) — LaTeX source + compiled PDF of the methodology paper, with 4 publication-quality figures
- [`examples/`](./examples) — two minimal working scripts (reproduce Figure 2; apply filter to any drug)
- [`docs/`](./docs) — Methodology, data-source documentation, FAQ
- [`tests/`](./tests) — 33 unit tests for PRR, filter logic, and drug normalization (all pass)

## Key Findings

### Finding 1 — Filter removes 530,165 primary reports (3.5% of 15M deduplicated cases)
- `rpsr_cod='LIT'` (literature/solicitation via litigation source): 5,709 primaryids
- `occp_cod='LW'` (reporter occupation = lawyer): 524,456 primaryids
- Near-zero overlap; these capture two distinct submission channels

### Finding 2 — Litigated-drug signals collapse after filter
For drugs in active JPML MDL dockets (March 2026 reference):

| Drug | Reaction | n raw | n filtered | Drop % | MDL |
|------|----------|-------|-----------|--------|-----|
| Medroxyprogesterone | Meningioma | 1,676 | 86 | **94.9%** | MDL-3140 |
| Tenofovir Disoproxil | Bone Density Decreased | 5,329 | 20 | **99.6%** | Truvada state MDL |
| Tenofovir Disoproxil | Chronic Kidney Disease | 3,951 | 45 | **98.9%** | Truvada state MDL |
| Acetaminophen | Autism Spectrum Disorder | 2,136 | 1,387 | **35.1%** | MDL-3043 |
| Risperidone | Gynaecomastia | 2,829 | 703 | **75.2%** | Risperdal cascade |
| Pentosan Polysulfate | Maculopathy | 658 | 166 | **74.8%** | MDL-2973 |

### Finding 3 — Non-litigated-drug signals are preserved (filter is specific, not sensitive)
For drugs without active litigation:

| Drug | Reaction | n raw | n filtered | Drop % |
|------|----------|-------|-----------|--------|
| Mircera (Methoxy PEG Epoetin Beta) | Drug Hypersensitivity | 1,130 | 1,130 | **0.0%** |
| Palbociclib | Second Primary Malignancy | 211 | 211 | **0.0%** |
| Vedolizumab | Pregnancy | 725 | 724 | **0.1%** |
| Infliximab | Lupus-like Syndrome | 371 | 371 | **0.0%** |

Wilcoxon signed-rank test, litigated vs non-litigated drugs: W = 4,600, p < 0.001.

## Reproducibility

Entire analysis reproduces from raw FAERS quarterly ASCII files using only public data. Steps:

```bash
# 1. Install
git clone https://github.com/shizhigu/faers-lit-filter
cd faers-lit-filter
pip install -e ".[dev]"

# 2. Download FAERS ASCII quarterly files to data/
#    Script: scripts/download_faers.sh  (uses curl; no API key required)
bash scripts/download_faers.sh

# 3. Run the analysis pipeline (approximately 30-60 min on a laptop)
python -m src.pipeline.core_pipeline          # PRR + dedup + normalize
python -m src.pipeline.stimulated_filter      # apply two-field filter
python -m src.analysis.mdl_classify           # cross-reference JPML
python -m src.analysis.trajectory             # per-quarter time series

# 4. Regenerate paper figures
python -m src.plotting.make_figures

# 5. Build paper PDF (requires TeX Live)
cd paper && make
```

The 530,165-primaryid blacklist is regenerated from scratch each run against the latest FAERS snapshot.

## Citation

If you use this filter or the blacklist in your research, please cite:

```bibtex
@misc{faers_litigation_filter_2026,
  author       = {Shizhi Gu},
  title        = {FAERS Litigation-Reporting Filter: A Two-Field Correction
                  for Disproportionality Analysis},
  year         = {2026},
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.19603989},
  url          = {https://doi.org/10.5281/zenodo.19603989}
}
```

See [`CITATION.cff`](./CITATION.cff) for GitHub's citation widget, and [`paper/main.tex`](./paper/main.tex) for the full preprint.

## Limitations

Honestly documented:

1. **Filter captures only two specific fields.** Other stimulated-reporting channels exist (consumer-via-attorney-website, advocacy-group campaigns, social media cascades) that are not captured. The 3.5% figure is a floor, not ceiling.

2. **Effect may be lower on the most recent MDLs.** Acetaminophen-autism MDL 3043 was dismissed in 2023; after dismissal some reports migrated to parent-reporter channels, reducing observed filter impact from ~75% to 35%.

3. **Non-US regulatory databases not analyzed.** EudraVigilance and VigiBase have different field structures; filter equivalents need to be identified separately.

4. **No gold-standard validation.** We do not have plaintiff law-firm public rosters or private-investigator-confirmed submissions against which to validate. The filter's specificity (near-zero drop on non-litigated drugs) is the main supporting evidence.

5. **Interpretation of residual signals.** After filter application, residual signals for litigated drugs are smaller but nonzero. We do not claim these residual signals are pure noise; they represent the signal that exists independent of litigation cascades and should be evaluated by standard pharmacovigilance criteria.

## License

Code: [MIT License](./LICENSE).
Documentation and paper: [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/).
Blacklist (list of 530,165 primaryids): Public domain (derived from FDA public data).

## Contact

Shizhi Gu — independent researcher. Contact via GitHub issues or shizhigu97@gmail.com.

## Acknowledgments

This work uses public FAERS data from the U.S. Food and Drug Administration. The JPML active-MDL list is reproduced from the Judicial Panel on Multidistrict Litigation public reports.
