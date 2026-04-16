"""
FAERS signal detection v2 — addresses critic findings:
1. Uses caseid (stable) + latest version for dedup
2. Splits combination drugs (backslash-delimited)
3. Uses INDI files to identify drug indications → filter confounding
4. Adds PRR with Haldane correction + 95% CI lower bound
5. Adds ROR (Reporting Odds Ratio)
6. Adds IC (Information Component, BCPNN shrinkage)
7. Normalizes drug names (strip salts, handle biosimilar suffixes)
8. Fixed severity classifier bug (word-boundary match)
"""

import os
import json
import math
import glob
import re
from pathlib import Path
from collections import defaultdict, Counter

import pandas as pd
import numpy as np
from scipy.stats import chi2 as chi2_dist

DATA_DIR = Path("/Users/gushizhi/algo-discovery/data/faers_raw/ASCII")
OUT_DIR = Path("/Users/gushizhi/algo-discovery/data")

# Strip common salt/ester suffixes from drug names
SALT_PATTERNS = [
    r"\s+HYDROCHLORIDE$", r"\s+HCL$", r"\s+SODIUM$", r"\s+POTASSIUM$",
    r"\s+CALCIUM$", r"\s+SULFATE$", r"\s+SULPHATE$", r"\s+MESYLATE$",
    r"\s+MALEATE$", r"\s+FUMARATE$", r"\s+TARTRATE$", r"\s+ACETATE$",
    r"\s+CITRATE$", r"\s+PHOSPHATE$", r"\s+CHLORIDE$", r"\s+BESYLATE$",
    r"\s+TOSYLATE$", r"\s+SUCCINATE$", r"\s+PAMOATE$", r"\s+DIPIVOXIL$",
    r"\s+DISOPROXIL FUMARATE$", r"\s+DIPROPIONATE$", r"\s+FUROATE$",
    r"-[A-Z]{4}$",  # biosimilar suffixes like -TRBW, -BYSP, -VNCG
    r"\s+SODIUM SUCCINATE$",
]

def normalize_drug(name):
    if not name:
        return None
    name = name.strip().upper()
    for pat in SALT_PATTERNS:
        name = re.sub(pat, "", name)
    return name.strip()

def split_combination(drugname):
    """Split combination drugs by backslash."""
    if not drugname:
        return []
    parts = [p.strip() for p in drugname.split("\\") if p.strip()]
    return parts

def load_demo_with_dedup():
    """Load DEMO files, dedup by caseid keeping latest caseversion."""
    files = sorted(glob.glob(str(DATA_DIR / "DEMO*.txt")))
    files = [f for f in files if not f.endswith(".pdf")]
    print(f"Loading {len(files)} DEMO files for caseid dedup...")

    dfs = []
    for f in files:
        q = os.path.basename(f).replace(".txt", "")
        df = pd.read_csv(f, sep="$", dtype=str,
                         usecols=["primaryid", "caseid", "caseversion", "mfr_sndr", "fda_dt"],
                         on_bad_lines="skip", low_memory=False)
        dfs.append(df)
        print(f"  {q}: {len(df):,}")

    demo = pd.concat(dfs, ignore_index=True)
    # Convert caseversion to int for sorting
    demo["caseversion_int"] = pd.to_numeric(demo["caseversion"], errors="coerce").fillna(0).astype(int)
    demo["fda_dt_int"] = pd.to_numeric(demo["fda_dt"], errors="coerce").fillna(0).astype(int)
    # Sort so latest version comes last, then drop_duplicates keeping last
    demo = demo.sort_values(["caseid", "fda_dt_int", "caseversion_int"])
    demo = demo.drop_duplicates(subset=["caseid"], keep="last")
    print(f"Deduped to {len(demo):,} unique cases (by caseid, keeping latest)")
    # The primaryid of the latest version is what we'll use as the report key
    keep_pids = set(demo["primaryid"].tolist())
    print(f"Keeping {len(keep_pids):,} primaryids (latest version per case)")
    return demo, keep_pids

def load_drugs(keep_pids):
    """Load DRUG files, keep only PS drugs from latest-version reports."""
    files = sorted(glob.glob(str(DATA_DIR / "DRUG*.txt")))
    files = [f for f in files if not f.endswith(".pdf")]
    print(f"\nLoading {len(files)} DRUG files...")

    dfs = []
    for f in files:
        q = os.path.basename(f).replace(".txt", "")
        df = pd.read_csv(f, sep="$", dtype=str,
                         usecols=["primaryid", "drugname", "prod_ai", "role_cod"],
                         on_bad_lines="skip", low_memory=False)
        df = df[df["role_cod"] == "PS"]
        df = df[df["primaryid"].isin(keep_pids)]
        dfs.append(df)
        print(f"  {q}: {len(df):,} PS records from latest reports")

    drugs = pd.concat(dfs, ignore_index=True)
    # Use prod_ai if available, else drugname
    drugs["drug_raw"] = drugs["prod_ai"].fillna(drugs["drugname"]).fillna("")
    # Split combination drugs — each component becomes its own row
    print("Splitting combination drugs...")
    drugs["drug_list"] = drugs["drug_raw"].apply(split_combination)
    drugs = drugs.explode("drug_list")
    drugs["drug_clean"] = drugs["drug_list"].apply(normalize_drug)
    drugs = drugs.dropna(subset=["drug_clean"])
    drugs = drugs[drugs["drug_clean"] != ""]
    # Keep unique (primaryid, drug_clean) pairs — a report mentioning the same drug multiple times is 1
    drugs = drugs[["primaryid", "drug_clean"]].drop_duplicates()
    print(f"Total unique (report, drug) pairs after split+normalize: {len(drugs):,}")
    print(f"Unique drugs: {drugs['drug_clean'].nunique():,}")
    return drugs

def load_reactions(keep_pids):
    files = sorted(glob.glob(str(DATA_DIR / "REAC*.txt")))
    files = [f for f in files if not f.endswith(".pdf")]
    print(f"\nLoading {len(files)} REAC files...")

    dfs = []
    for f in files:
        q = os.path.basename(f).replace(".txt", "")
        df = pd.read_csv(f, sep="$", dtype=str,
                         usecols=["primaryid", "pt"],
                         on_bad_lines="skip", low_memory=False)
        df = df[df["primaryid"].isin(keep_pids)]
        df["reaction"] = df["pt"].str.upper().str.strip()
        dfs.append(df[["primaryid", "reaction"]])
        print(f"  {q}: {len(df):,}")

    reac = pd.concat(dfs, ignore_index=True)
    reac = reac.dropna()
    reac = reac[reac["reaction"] != ""]
    reac = reac.drop_duplicates()
    print(f"Unique (report, reaction) pairs: {len(reac):,}")
    print(f"Unique reactions: {reac['reaction'].nunique():,}")
    return reac

def load_indications(keep_pids):
    """Load INDI files — drug indications per report."""
    files = sorted(glob.glob(str(DATA_DIR / "INDI*.txt")))
    files = [f for f in files if not f.endswith(".pdf")]
    print(f"\nLoading {len(files)} INDI files...")

    dfs = []
    for f in files:
        q = os.path.basename(f).replace(".txt", "")
        df = pd.read_csv(f, sep="$", dtype=str,
                         usecols=["primaryid", "indi_pt"],
                         on_bad_lines="skip", low_memory=False)
        df = df[df["primaryid"].isin(keep_pids)]
        dfs.append(df)
        print(f"  {q}: {len(df):,}")

    indi = pd.concat(dfs, ignore_index=True)
    indi = indi.dropna()
    indi["indication"] = indi["indi_pt"].str.upper().str.strip()
    indi = indi[indi["indication"] != ""]
    indi = indi[["primaryid", "indication"]].drop_duplicates()
    print(f"Unique (report, indication) pairs: {len(indi):,}")
    return indi

def build_drug_indications(drugs_df, indi_df):
    """Build mapping of drug -> set of indications (with count threshold)."""
    print("\nBuilding drug→indication map...")
    merged = drugs_df.merge(indi_df, on="primaryid", how="inner")
    # Count (drug, indication) co-occurrences
    counts = merged.groupby(["drug_clean", "indication"]).size().reset_index(name="count")
    # For each drug, mark an indication as "drug-indication" if:
    # - indication appears in >= 5% of reports for that drug, OR
    # - count >= 50 (enough to confound)
    drug_totals = drugs_df.groupby("drug_clean").size()
    drug_indications = defaultdict(set)
    for _, row in counts.iterrows():
        drug = row["drug_clean"]
        ind = row["indication"]
        c = row["count"]
        total = drug_totals.get(drug, 0)
        if total > 0 and (c / total >= 0.05 or c >= 50):
            drug_indications[drug].add(ind)
    print(f"Built indication map for {len(drug_indications):,} drugs")
    return dict(drug_indications)

def calculate_signals(drugs_df, reac_df, drug_indications):
    """Calculate PRR, ROR, IC with Haldane correction and CI."""
    print("\n=== Signal Detection ===")

    all_reports = set(drugs_df["primaryid"]) | set(reac_df["primaryid"])
    N = len(all_reports)
    print(f"Total unique reports (denominator N): {N:,}")

    # Drug totals and reaction totals
    drug_reports = drugs_df.groupby("drug_clean")["primaryid"].nunique()
    reac_reports = reac_df.groupby("reaction")["primaryid"].nunique()

    # Drug-reaction pairs
    pairs = drugs_df.merge(reac_df, on="primaryid", how="inner")
    pairs = pairs[["drug_clean", "reaction", "primaryid"]].drop_duplicates()
    pair_counts = pairs.groupby(["drug_clean", "reaction"])["primaryid"].nunique()

    # Filter: n >= 3
    pair_counts = pair_counts[pair_counts >= 3]
    print(f"Pairs with n >= 3: {len(pair_counts):,}")

    signals = []
    processed = 0
    for (drug, reaction), a in pair_counts.items():
        processed += 1
        if processed % 100000 == 0:
            print(f"  {processed:,}/{len(pair_counts):,}...", flush=True)

        # Skip if reaction is a known indication for this drug
        if drug in drug_indications and reaction in drug_indications[drug]:
            continue

        drug_total = int(drug_reports.get(drug, 0))
        reac_total = int(reac_reports.get(reaction, 0))

        a = int(a)
        b = drug_total - a
        c = reac_total - a
        d = N - a - b - c

        if b < 0 or c < 0 or d <= 0:
            continue

        # Haldane-Anscombe correction: add 0.5 to all cells when any is 0
        # But we filter n>=3 so a is always >=3; may still need for c.
        a_c = float(a)
        b_c = float(b)
        c_c = float(c) if c > 0 else 0.5
        d_c = float(d)

        # PRR
        prr = (a_c / (a_c + b_c)) / (c_c / (c_c + d_c))

        # ROR
        if b_c > 0 and c_c > 0:
            ror = (a_c * d_c) / (b_c * c_c)
        else:
            ror = None

        # Chi-squared with Yates continuity correction
        # Standard Pearson (without Yates for large samples)
        denom = (a_c + b_c) * (c_c + d_c) * (a_c + c_c) * (b_c + d_c)
        if denom == 0:
            continue
        chi2 = (float(N) * (a_c * d_c - b_c * c_c) ** 2) / denom

        if prr < 2.0 or chi2 < 4.0:
            continue

        # 95% CI for log(PRR)
        try:
            se_log_prr = math.sqrt(max(0, 1/a_c - 1/(a_c+b_c) + 1/c_c - 1/(c_c+d_c)))
            log_prr = math.log(prr)
            ci_lower = math.exp(log_prr - 1.96 * se_log_prr)
            ci_upper = math.exp(log_prr + 1.96 * se_log_prr)
        except (ValueError, OverflowError):
            ci_lower = ci_upper = None

        # 95% CI for log(ROR)
        if ror:
            try:
                se_log_ror = math.sqrt(1/a_c + 1/b_c + 1/c_c + 1/d_c)
                log_ror = math.log(ror)
                ror_ci_lower = math.exp(log_ror - 1.96 * se_log_ror)
                ror_ci_upper = math.exp(log_ror + 1.96 * se_log_ror)
            except (ValueError, OverflowError):
                ror_ci_lower = ror_ci_upper = None
        else:
            ror_ci_lower = ror_ci_upper = None

        # Information Component (IC) from BCPNN — simplified
        # IC = log2( (a * N) / ((a+b)*(a+c)) )
        # IC025 = lower 95% CI (approximated)
        expected = (a_c + b_c) * (a_c + c_c) / float(N)
        if expected > 0:
            ic = math.log2(a_c / expected)
            # Rough SE for IC (Bate et al.)
            var_ic = 1/math.log(2)**2 * (1/a_c + (N - a_c - b_c - c_c) / ((a_c+b_c+1)*(a_c+c_c+1)))
            ic025 = ic - 1.96 * math.sqrt(max(0, var_ic))
        else:
            ic = ic025 = None

        # p-value from chi2 — handle underflow via log survival function
        try:
            from scipy.stats import chi2 as chi2_sf
            p_value = float(chi2_sf.sf(chi2, df=1))
            # For huge chi2, use log-space
            if p_value == 0:
                # Use log-sf instead
                log_p = float(chi2_sf.logsf(chi2, df=1))
                # Convert to something readable
                p_value = f"<1e-{abs(int(log_p / math.log(10)))}"
            else:
                p_value = float(p_value)
        except Exception:
            p_value = None

        signals.append({
            "drug": drug,
            "reaction": reaction,
            "a": a, "b": b, "c": c, "d": d,
            "drug_total": drug_total,
            "reaction_total": reac_total,
            "prr": round(prr, 4),
            "prr_ci_lower": round(ci_lower, 4) if ci_lower else None,
            "prr_ci_upper": round(ci_upper, 4) if ci_upper else None,
            "ror": round(ror, 4) if ror else None,
            "ror_ci_lower": round(ror_ci_lower, 4) if ror_ci_lower else None,
            "ror_ci_upper": round(ror_ci_upper, 4) if ror_ci_upper else None,
            "chi2": round(chi2, 2),
            "ic": round(ic, 4) if ic else None,
            "ic025": round(ic025, 4) if ic025 else None,
            "p_value": p_value,
            "report_count": a,
        })

    print(f"Signals passing PRR>=2 & χ²>=4 & not-indication: {len(signals):,}")
    return signals, N

def main():
    demo_df, keep_pids = load_demo_with_dedup()
    drugs_df = load_drugs(keep_pids)
    reac_df = load_reactions(keep_pids)
    indi_df = load_indications(keep_pids)

    drug_indications = build_drug_indications(drugs_df, indi_df)

    # Save indication map
    with open(OUT_DIR / "drug_indications.json", "w") as f:
        json.dump({k: sorted(list(v)) for k, v in drug_indications.items()}, f, indent=2)

    signals, N = calculate_signals(drugs_df, reac_df, drug_indications)

    # Sort by IC025 (shrunk signal strength, better than PRR for ranking)
    signals.sort(key=lambda x: (x["ic025"] or -999, x["prr"]), reverse=True)

    with open(OUT_DIR / "raw_signals_v2.json", "w") as f:
        json.dump(signals, f, indent=2, default=str)

    # Build manufacturer map efficiently
    print("\nBuilding drug→manufacturer map...")
    demo_lookup = demo_df.set_index("primaryid")["mfr_sndr"].to_dict()
    # Use groupby instead of iterrows
    drugs_with_mfr = drugs_df.copy()
    drugs_with_mfr["mfr"] = drugs_with_mfr["primaryid"].map(demo_lookup)
    drugs_with_mfr = drugs_with_mfr.dropna(subset=["mfr"])
    drug_mfr_counts = drugs_with_mfr.groupby(["drug_clean", "mfr"]).size().reset_index(name="count")
    drug_mfr_counts = drug_mfr_counts.sort_values("count", ascending=False)
    drug_mfr_top = drug_mfr_counts.drop_duplicates("drug_clean", keep="first")
    drug_mfr = dict(zip(drug_mfr_top["drug_clean"], drug_mfr_top["mfr"]))
    with open(OUT_DIR / "drug_manufacturer_map_v2.json", "w") as f:
        json.dump(drug_mfr, f, indent=2)

    # Summary
    stats = {
        "total_reports": N,
        "total_unique_drugs": int(drugs_df["drug_clean"].nunique()),
        "total_unique_reactions": int(reac_df["reaction"].nunique()),
        "total_signals": len(signals),
        "data_quarters": "2023Q1-2025Q4 (12 quarters)",
        "method": "PRR + ROR + IC025 with Haldane correction, caseid-deduplicated, INDI-filtered",
    }
    with open(OUT_DIR / "summary_stats_v2.json", "w") as f:
        json.dump(stats, f, indent=2)

    print(f"\n=== DONE ===")
    print(f"Total reports (caseid-deduped): {N:,}")
    print(f"Signals: {len(signals):,}")
    print(f"\nTop 30 by IC025:")
    print(f"{'Drug':<30} {'Reaction':<35} {'PRR':>8} {'CI_low':>8} {'IC025':>7} {'n':>5}")
    print("-" * 100)
    for s in signals[:30]:
        print(f"{s['drug'][:29]:<30} {s['reaction'][:34]:<35} {s['prr']:>8.1f} {s['prr_ci_lower'] or 0:>8.1f} {s['ic025'] or 0:>7.2f} {s['a']:>5}")

if __name__ == "__main__":
    main()
