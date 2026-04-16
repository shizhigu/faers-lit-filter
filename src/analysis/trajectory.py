"""
Phase 9: Compute per-quarter PRR trajectories for candidate novel signals.
Validates whether signals are:
- Temporally persistent (present for multiple quarters)
- Growing (PRR rising over time) — "manufacturer should have known"
- Emerging (new post-2020)
- Declining (fading)

Focus on drugs most likely to contain viable leads (from phase8 output + a few more).
"""

import os
import json
import math
import glob
import re
from pathlib import Path
from collections import defaultdict

import pandas as pd
import numpy as np

DATA_DIR = Path("/Users/gushizhi/algo-discovery/data/faers_raw/ASCII")
OUT_DIR = Path("/Users/gushizhi/algo-discovery/data")

SALT_PATTERNS = [
    r"\s+HYDROCHLORIDE$", r"\s+HCL$", r"\s+SODIUM$", r"\s+POTASSIUM$",
    r"\s+CALCIUM$", r"\s+SULFATE$", r"\s+SULPHATE$", r"\s+MESYLATE$",
    r"\s+MALEATE$", r"\s+FUMARATE$", r"\s+TARTRATE$", r"\s+ACETATE$",
    r"\s+CITRATE$", r"\s+PHOSPHATE$", r"\s+CHLORIDE$", r"\s+BESYLATE$",
    r"\s+TOSYLATE$", r"\s+SUCCINATE$", r"\s+PAMOATE$", r"\s+DIPIVOXIL$",
    r"\s+DISOPROXIL FUMARATE$", r"\s+DIPROPIONATE$", r"\s+FUROATE$",
    r"-[A-Z]{4}$",
    r"\s+SODIUM SUCCINATE$",
]

def normalize_drug(name):
    if not name:
        return None
    n = name.strip().upper()
    for pat in SALT_PATTERNS:
        n = re.sub(pat, "", n)
    return n.strip()

def quarter_from_filename(fname):
    """DRUG15Q1.txt → 2015Q1"""
    m = re.match(r"DRUG(\d{2})Q(\d)", fname)
    if not m:
        return None
    yy, q = int(m.group(1)), int(m.group(2))
    year = 2000 + yy
    return f"{year}Q{q}"

def load_quarter(quarter):
    """Load a single quarter — return (drug_rows, reac_rows) as (primaryid, drug) and (primaryid, reaction) DataFrames."""
    yy = quarter[2:4]
    q = quarter[-1]
    drug_file = DATA_DIR / f"DRUG{yy}Q{q}.txt"
    reac_file = DATA_DIR / f"REAC{yy}Q{q}.txt"
    demo_file = DATA_DIR / f"DEMO{yy}Q{q}.txt"

    if not drug_file.exists() or not reac_file.exists():
        return None, None, 0

    # DEMO for N (unique reports)
    try:
        demo = pd.read_csv(demo_file, sep="$", dtype=str, usecols=["primaryid", "caseid", "caseversion"],
                           on_bad_lines="skip", low_memory=False)
    except (ValueError, KeyError):
        # Older schemas might use ISR
        try:
            demo = pd.read_csv(demo_file, sep="$", dtype=str, usecols=["primaryid", "caseid"],
                               on_bad_lines="skip", low_memory=False)
        except Exception:
            return None, None, 0
    # Dedup by caseid keeping first
    demo = demo.drop_duplicates(subset=["caseid"], keep="first")
    keep_pids = set(demo["primaryid"])
    N_q = len(keep_pids)

    # DRUG
    try:
        drug = pd.read_csv(drug_file, sep="$", dtype=str, usecols=["primaryid", "drugname", "prod_ai", "role_cod"],
                           on_bad_lines="skip", low_memory=False)
    except (ValueError, KeyError):
        return None, None, 0
    drug = drug[drug["role_cod"] == "PS"]
    drug = drug[drug["primaryid"].isin(keep_pids)]
    drug["drug_raw"] = drug["prod_ai"].fillna(drug["drugname"]).fillna("")
    # Split combination drugs
    drug["drug_list"] = drug["drug_raw"].str.split("\\")
    drug = drug.explode("drug_list")
    drug["drug_clean"] = drug["drug_list"].apply(normalize_drug)
    drug = drug.dropna(subset=["drug_clean"])
    drug = drug[drug["drug_clean"] != ""]
    drug = drug[["primaryid", "drug_clean"]].drop_duplicates()

    # REAC
    reac = pd.read_csv(reac_file, sep="$", dtype=str, usecols=["primaryid", "pt"],
                       on_bad_lines="skip", low_memory=False)
    reac = reac[reac["primaryid"].isin(keep_pids)]
    reac["reaction"] = reac["pt"].str.upper().str.strip()
    reac = reac.dropna()
    reac = reac[reac["reaction"] != ""]
    reac = reac[["primaryid", "reaction"]].drop_duplicates()

    return drug, reac, N_q

def compute_prr(a, b, c, d):
    if (a + b) == 0 or (c + d) == 0 or c == 0:
        return None
    return (a / (a + b)) / (c / (c + d))

def main():
    # Target signals: viable leads from Phase 8 + a few high-interest candidates
    with open(OUT_DIR / "viable_leads.json") as f:
        viable = json.load(f)
    # Also include top classified signals for validation
    with open(OUT_DIR / "classified_signals.json") as f:
        classified = json.load(f)

    # Select top 30 viable + top 20 ACTIVE_MDL (as validation anchors)
    targets = viable[:30]
    mdl_anchors = [s for s in classified if s.get("litigation_status") == "ACTIVE_MDL"][:20]
    all_targets = targets + mdl_anchors
    target_pairs = [(s["drug"], s["reaction"]) for s in all_targets]
    print(f"Tracking {len(target_pairs)} (drug, reaction) pairs across all quarters")

    # Enumerate all quarters
    quarters = []
    drug_files = sorted(glob.glob(str(DATA_DIR / "DRUG*Q*.txt")))
    for f in drug_files:
        q = quarter_from_filename(os.path.basename(f))
        if q:
            quarters.append(q)
    quarters = sorted(set(quarters))
    print(f"Quarters to process: {len(quarters)} ({quarters[0]} to {quarters[-1]})")

    # Collect per-quarter data for all target pairs
    results = defaultdict(lambda: defaultdict(dict))  # {(drug, reaction): {quarter: {a, drug_total, reac_total, N, prr}}}

    # To save memory, process quarter by quarter
    for quarter in quarters:
        print(f"  {quarter}...", end="", flush=True)
        drug, reac, N_q = load_quarter(quarter)
        if drug is None:
            print(" SKIP")
            continue

        # Aggregate counts per (drug, reaction)
        drug_totals = drug.groupby("drug_clean")["primaryid"].nunique().to_dict()
        reac_totals = reac.groupby("reaction")["primaryid"].nunique().to_dict()

        # Merge for pairs
        merged = drug.merge(reac, on="primaryid", how="inner")
        pair_counts = merged.groupby(["drug_clean", "reaction"])["primaryid"].nunique()

        for (d, r) in target_pairs:
            a = int(pair_counts.get((d, r), 0))
            dt = int(drug_totals.get(d, 0))
            rt = int(reac_totals.get(r, 0))
            b = dt - a
            c = rt - a
            dd = N_q - a - b - c
            prr = None
            if a >= 3 and b >= 0 and c > 0 and dd > 0:
                prr = compute_prr(a, b, c, dd)
            results[(d, r)][quarter] = {
                "a": a, "b": b, "c": c, "d": dd, "N": N_q,
                "drug_total": dt, "reac_total": rt,
                "prr": round(prr, 2) if prr else None,
            }
        print(f" N={N_q:,}")

    # Build trajectory summary for each signal
    trajectories = []
    for (drug, reaction), quarterly in results.items():
        ts = sorted(quarterly.items())
        first_q_with_signal = None
        total_n = 0
        prrs_by_year = defaultdict(list)
        for q, data in ts:
            if data["a"] >= 3:
                if first_q_with_signal is None:
                    first_q_with_signal = q
                total_n += data["a"]
            if data["prr"]:
                year = int(q[:4])
                prrs_by_year[year].append(data["prr"])

        # Trajectory slope: linear regression of avg PRR on year (for years with data)
        if len(prrs_by_year) >= 3:
            years = sorted(prrs_by_year.keys())
            avg_prrs = [np.mean(prrs_by_year[y]) for y in years]
            # Simple slope
            x = np.array(years, dtype=float)
            y = np.array(avg_prrs, dtype=float)
            slope = np.polyfit(x, y, 1)[0] if len(x) > 1 else 0
            trajectory = "growing" if slope > 0.5 else ("declining" if slope < -0.5 else "stable")
        else:
            slope = 0
            trajectory = "insufficient_data"

        # Years where signal existed
        years_present = sorted(set([int(q[:4]) for q, d in ts if d["a"] >= 3]))
        first_year = min(years_present) if years_present else None
        signal_age_years = 2025 - first_year if first_year else 0

        trajectories.append({
            "drug": drug,
            "reaction": reaction,
            "first_quarter": first_q_with_signal,
            "first_year": first_year,
            "signal_age_years": signal_age_years,
            "trajectory": trajectory,
            "slope": round(float(slope), 2),
            "total_reports_all_time": total_n,
            "years_present": years_present,
            "quarterly_timeseries": [
                {"quarter": q, "n": d["a"], "prr": d["prr"]}
                for q, d in sorted(quarterly.items())
                if d["a"] >= 3
            ],
        })

    # Save
    with open(OUT_DIR / "signal_trajectories.json", "w") as f:
        json.dump(trajectories, f, indent=2)

    # Print summary
    print(f"\n=== TRAJECTORY SUMMARY ===")
    print(f"Tracked {len(trajectories)} signals across {len(quarters)} quarters")
    print(f"\n{'Drug':<28} {'Reaction':<35} {'First Yr':>8} {'Age':>4} {'Traj':>10} {'Slope':>7} {'TotN':>7}")
    print("-" * 110)
    trajectories.sort(key=lambda x: (x["signal_age_years"], x["total_reports_all_time"]), reverse=True)
    for t in trajectories:
        fy = t["first_year"] or "N/A"
        print(f"{t['drug'][:27]:<28} {t['reaction'][:34]:<35} {fy:>8} {t['signal_age_years']:>4} {t['trajectory']:>10} {t['slope']:>7.1f} {t['total_reports_all_time']:>7}")

if __name__ == "__main__":
    main()
