"""Example: apply the two-field stimulated-reporting filter to any drug.

Given a (drug, reaction) pair, compute PRR before and after filter.
Requires the local FAERS data + blacklist to already be generated
(run the pipeline first — see docs/METHODOLOGY.md).

Usage:
    python examples/apply_filter_to_your_drug.py "PALBOCICLIB" "SECOND PRIMARY MALIGNANCY"
"""
import sys
import json
from pathlib import Path


def apply_filter(drug_name: str, reaction_name: str, data_dir: Path = Path("data")):
    """Compute raw and filtered PRR for one (drug, reaction) pair.

    Returns dict with: {drug, reaction, n_raw, n_filtered, prr_raw, prr_filtered, drop_pct}.
    """
    # Load pipeline outputs (assumes you've run the pipeline)
    raw = data_dir / "raw_signals_v2.json"
    filt = data_dir / "signals_no_stimulated.json"

    if not raw.exists() or not filt.exists():
        raise FileNotFoundError(
            f"Expected pipeline outputs at {raw} and {filt}. "
            "Run `python -m src.pipeline.core_pipeline` and "
            "`python -m src.pipeline.stimulated_filter` first."
        )

    with open(raw) as f:
        raw_sigs = {(s["drug"], s["reaction"]): s for s in json.load(f)}
    with open(filt) as f:
        filt_sigs = {(s["drug"], s["reaction"]): s for s in json.load(f)}

    key = (drug_name.upper(), reaction_name.upper())
    r = raw_sigs.get(key)
    f = filt_sigs.get(key)

    if not r:
        return {"error": f"No raw signal found for {key}. Check spelling / pipeline coverage."}

    result = {
        "drug": key[0],
        "reaction": key[1],
        "n_raw": r["a"],
        "prr_raw": r["prr"],
        "n_filtered": f["a"] if f else 0,
        "prr_filtered": f["prr"] if f else None,
        "drop_pct": round(100 * (r["a"] - (f["a"] if f else 0)) / r["a"], 1) if r["a"] > 0 else 0,
    }
    return result


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)

    drug, reaction = sys.argv[1], sys.argv[2]
    result = apply_filter(drug, reaction)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
