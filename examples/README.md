# Examples

Minimal working scripts demonstrating filter use.

## `reproduce_figure2.py`
Regenerates Figure 2 of the paper (signal-reduction bars) from hard-coded
pipeline output. No FAERS download required. Runs in < 5 seconds.

```bash
python examples/reproduce_figure2.py
```

## `apply_filter_to_your_drug.py`
Given any (drug, reaction) pair, reports PRR before and after the filter.
Requires the full pipeline to have been run first (which produces
`data/raw_signals_v2.json` and `data/signals_no_stimulated.json`).

```bash
python examples/apply_filter_to_your_drug.py "PALBOCICLIB" "SECOND PRIMARY MALIGNANCY"
# {"drug": "PALBOCICLIB", "reaction": "SECOND PRIMARY MALIGNANCY",
#  "n_raw": 211, "prr_raw": 26.6,
#  "n_filtered": 211, "prr_filtered": 26.4,
#  "drop_pct": 0.0}
```

## Coming in v1.1
- Jupyter notebook tutorial
- Integration with `openFDA` API (query without full download)
- Cross-validation against EudraVigilance fields
