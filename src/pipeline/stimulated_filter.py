"""
Phase 11: Filter stimulated reports (law-firm-solicited) from FAERS.

Critic finding: FAERS RPSR and DEMO files have fields that identify
law-firm-solicited reports. Never filtered in prior analyses.

- RPSR.rpsr_cod = 'LIT' → literature/solicited via litigation source
- DEMO.occp_cod = 'LW' → reporter was a lawyer

This script:
1. Scans ALL 44 quarters for stimulated-report primaryids
2. Writes the blacklist to data/stimulated_report_ids.json
3. Re-runs core analysis filtering these out
4. Compares before/after signal counts for validated MDL drugs
"""

import os
import json
import glob
import math
import re
from pathlib import Path
from collections import defaultdict
import pandas as pd
import numpy as np
from scipy.stats import chi2 as chi2_dist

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
    if not name: return None
    n = name.strip().upper()
    for pat in SALT_PATTERNS:
        n = re.sub(pat, "", n)
    return n.strip()

def scan_stimulated_reports():
    """Find all primaryids tied to litigation-solicited or lawyer reports."""
    lit_pids = set()
    lw_pids = set()

    rpsr_files = sorted(glob.glob(str(DATA_DIR / "RPSR*.txt")))
    print(f"Scanning {len(rpsr_files)} RPSR files for rpsr_cod='LIT'...")
    for f in rpsr_files:
        try:
            df = pd.read_csv(f, sep="$", dtype=str, usecols=["primaryid", "rpsr_cod"],
                             on_bad_lines="skip", low_memory=False)
            lit = df[df["rpsr_cod"] == "LIT"]
            lit_pids.update(lit["primaryid"].tolist())
        except Exception as e:
            print(f"  {os.path.basename(f)}: err {e}")
    print(f"  LIT-sourced primaryids: {len(lit_pids):,}")

    demo_files = sorted(glob.glob(str(DATA_DIR / "DEMO*.txt")))
    print(f"Scanning {len(demo_files)} DEMO files for occp_cod='LW' (lawyer)...")
    for f in demo_files:
        try:
            df = pd.read_csv(f, sep="$", dtype=str, usecols=["primaryid", "occp_cod"],
                             on_bad_lines="skip", low_memory=False)
            lw = df[df["occp_cod"] == "LW"]
            lw_pids.update(lw["primaryid"].tolist())
        except Exception as e:
            print(f"  {os.path.basename(f)}: err {e}")
    print(f"  LW-reporter primaryids: {len(lw_pids):,}")

    all_stim = lit_pids | lw_pids
    print(f"\nTotal unique stimulated-report primaryids: {len(all_stim):,}")

    with open(OUT_DIR / "stimulated_report_ids.json", "w") as f:
        json.dump({"rpsr_lit": sorted(list(lit_pids)),
                   "occp_lw": sorted(list(lw_pids)),
                   "all_stimulated": sorted(list(all_stim))}, f)
    return all_stim

def load_2023_2025_filtered(stim_pids):
    """Rebuild 2023-2025 dataset excluding stimulated reports."""
    print("\nRebuilding 2023-2025 dataset without stimulated reports...")

    # Load demo → dedup by caseid
    demo_dfs = []
    for y, q in [(yy, qq) for yy in [23, 24, 25] for qq in [1, 2, 3, 4]]:
        f = DATA_DIR / f"DEMO{y:02d}Q{q}.txt"
        if not f.exists():
            continue
        df = pd.read_csv(f, sep="$", dtype=str,
                         usecols=["primaryid", "caseid", "caseversion", "fda_dt", "occp_cod"],
                         on_bad_lines="skip", low_memory=False)
        demo_dfs.append(df)
    demo = pd.concat(demo_dfs, ignore_index=True)
    demo["caseversion_int"] = pd.to_numeric(demo["caseversion"], errors="coerce").fillna(0).astype(int)
    demo["fda_dt_int"] = pd.to_numeric(demo["fda_dt"], errors="coerce").fillna(0).astype(int)
    demo = demo.sort_values(["caseid", "fda_dt_int", "caseversion_int"])
    demo = demo.drop_duplicates(subset=["caseid"], keep="last")

    # Exclude stimulated
    before = len(demo)
    demo = demo[~demo["primaryid"].isin(stim_pids)]
    after = len(demo)
    print(f"  Unique cases: {before:,} → {after:,} (dropped {before-after:,} stimulated)")
    keep_pids = set(demo["primaryid"])

    # Load drugs
    drug_dfs = []
    for y, q in [(yy, qq) for yy in [23, 24, 25] for qq in [1, 2, 3, 4]]:
        f = DATA_DIR / f"DRUG{y:02d}Q{q}.txt"
        if not f.exists():
            continue
        df = pd.read_csv(f, sep="$", dtype=str,
                         usecols=["primaryid", "drugname", "prod_ai", "role_cod"],
                         on_bad_lines="skip", low_memory=False)
        df = df[df["role_cod"] == "PS"]
        df = df[df["primaryid"].isin(keep_pids)]
        drug_dfs.append(df)
    drug = pd.concat(drug_dfs, ignore_index=True)
    drug["drug_raw"] = drug["prod_ai"].fillna(drug["drugname"]).fillna("")
    drug["drug_list"] = drug["drug_raw"].str.split("\\")
    drug = drug.explode("drug_list")
    drug["drug_clean"] = drug["drug_list"].apply(normalize_drug)
    drug = drug.dropna(subset=["drug_clean"])
    drug = drug[drug["drug_clean"] != ""]
    drug = drug[["primaryid", "drug_clean"]].drop_duplicates()

    # Load reactions
    reac_dfs = []
    for y, q in [(yy, qq) for yy in [23, 24, 25] for qq in [1, 2, 3, 4]]:
        f = DATA_DIR / f"REAC{y:02d}Q{q}.txt"
        if not f.exists(): continue
        df = pd.read_csv(f, sep="$", dtype=str, usecols=["primaryid", "pt"],
                         on_bad_lines="skip", low_memory=False)
        df = df[df["primaryid"].isin(keep_pids)]
        df["reaction"] = df["pt"].str.upper().str.strip()
        reac_dfs.append(df[["primaryid", "reaction"]])
    reac = pd.concat(reac_dfs, ignore_index=True)
    reac = reac.dropna()
    reac = reac[reac["reaction"] != ""]
    reac = reac.drop_duplicates()

    return drug, reac, len(keep_pids)

def calculate_prr(a, b, c, d, N):
    if b < 0 or c < 0 or d <= 0:
        return None
    a_c = float(a); b_c = float(b)
    c_c = float(c) if c > 0 else 0.5; d_c = float(d)
    if (a_c + b_c) == 0 or (c_c + d_c) == 0 or c_c == 0:
        return None
    prr = (a_c / (a_c + b_c)) / (c_c / (c_c + d_c))
    denom = (a_c + b_c) * (c_c + d_c) * (a_c + c_c) * (b_c + d_c)
    if denom == 0: return None
    chi2 = (float(N) * (a_c * d_c - b_c * c_c) ** 2) / denom
    try:
        se = math.sqrt(max(0, 1/a_c - 1/(a_c+b_c) + 1/c_c - 1/(c_c+d_c)))
        log_prr = math.log(prr)
        ci_low = math.exp(log_prr - 1.96 * se)
        ci_up = math.exp(log_prr + 1.96 * se)
    except:
        ci_low = ci_up = None
    return {"prr": round(prr, 3), "chi2": round(chi2, 2),
            "ci_low": round(ci_low, 3) if ci_low else None,
            "ci_up": round(ci_up, 3) if ci_up else None}

def compute_filtered_signals(drug_df, reac_df, N):
    print(f"\nComputing signals on filtered dataset (N={N:,})...")
    drug_totals = drug_df.groupby("drug_clean")["primaryid"].nunique()
    reac_totals = reac_df.groupby("reaction")["primaryid"].nunique()
    pairs = drug_df.merge(reac_df, on="primaryid", how="inner")
    pair_counts = pairs.groupby(["drug_clean", "reaction"])["primaryid"].nunique()
    pair_counts = pair_counts[pair_counts >= 3]
    print(f"  Pairs with n>=3: {len(pair_counts):,}")

    signals = []
    for (drug, reaction), a in pair_counts.items():
        a = int(a)
        dt = int(drug_totals.get(drug, 0))
        rt = int(reac_totals.get(reaction, 0))
        b = dt - a; c = rt - a; d = N - a - b - c
        stats = calculate_prr(a, b, c, d, N)
        if not stats: continue
        if stats["prr"] < 2.0 or stats["chi2"] < 4.0: continue
        signals.append({
            "drug": drug, "reaction": reaction,
            "a": a, "b": b, "c": c, "d": d,
            "drug_total": dt, "reaction_total": rt,
            **stats
        })
    return signals

def main():
    # Step 1: Scan for stimulated report IDs
    stim_pids = scan_stimulated_reports()

    # Step 2: Rebuild 2023-2025 dataset filtered
    drug, reac, N = load_2023_2025_filtered(stim_pids)

    # Step 3: Compute signals
    filtered_signals = compute_filtered_signals(drug, reac, N)
    print(f"\nFiltered signals: {len(filtered_signals):,}")

    with open(OUT_DIR / "signals_no_stimulated.json", "w") as f:
        json.dump(filtered_signals, f, indent=2)

    # Step 4: Load original signals for comparison
    with open(OUT_DIR / "raw_signals_v2.json") as f:
        original = json.load(f)
    orig_map = {(s["drug"], s["reaction"]): s for s in original}

    # Compare for key MDL drugs (expect PRR drop if stimulated reporting was driving signal)
    check_pairs = [
        ("MEDROXYPROGESTERONE", "MENINGIOMA"),
        ("TENOFOVIR DISOPROXIL", "BONE DENSITY DECREASED"),
        ("TENOFOVIR DISOPROXIL", "CHRONIC KIDNEY DISEASE"),
        ("RISPERIDONE", "GYNAECOMASTIA"),
        ("ACETAMINOPHEN", "AUTISM SPECTRUM DISORDER"),
        ("FINASTERIDE", "ERECTILE DYSFUNCTION"),
        ("PENTOSAN POLYSULFATE", "MACULOPATHY"),
        ("MEDROXYPROGESTERONE", "INTRACRANIAL MENINGIOMA"),
        # Potentially novel candidates
        ("METHOXY POLYETHYLENE GLYCOL-EPOETIN BETA", "DRUG HYPERSENSITIVITY"),
        ("PALBOCICLIB", "SECOND PRIMARY MALIGNANCY"),
        ("VEDOLIZUMAB", "PREGNANCY"),
        ("INFLIXIMAB", "LUPUS-LIKE SYNDROME"),
    ]
    filt_map = {(s["drug"], s["reaction"]): s for s in filtered_signals}

    print("\n=== BEFORE vs AFTER Stimulated-Reporting Filter ===")
    print(f"{'Drug':<30} {'Reaction':<35} {'N_orig':>7} {'PRR_orig':>9} {'N_filt':>7} {'PRR_filt':>9} {'n Δ':>6} {'PRR Δ':>7}")
    print("-" * 115)
    for drug, reaction in check_pairs:
        orig = orig_map.get((drug, reaction))
        filt = filt_map.get((drug, reaction))
        if orig:
            on = orig["a"]; op = orig["prr"]
            fn = filt["a"] if filt else 0
            fp = filt["prr"] if filt else 0
            dn = fn - on
            dp = (fp - op) if filt else -op
            print(f"{drug[:29]:<30} {reaction[:34]:<35} {on:>7} {op:>9.1f} {fn:>7} {fp:>9.1f} {dn:>+6} {dp:>+7.1f}")

    # Compute summary: which signals had biggest drops
    deltas = []
    for (d, r), o in orig_map.items():
        f = filt_map.get((d, r))
        on, op = o["a"], o["prr"]
        if f:
            fn, fp = f["a"], f["prr"]
            delta_pct = (on - fn) / on * 100 if on > 0 else 0
        else:
            fn, fp = 0, 0
            delta_pct = 100
        if on >= 100:  # only look at meaningful signals
            deltas.append({
                "drug": d, "reaction": r,
                "n_orig": on, "n_filtered": fn,
                "prr_orig": op, "prr_filtered": fp,
                "n_drop_pct": round(delta_pct, 1)
            })
    deltas.sort(key=lambda x: x["n_drop_pct"], reverse=True)

    print(f"\n=== TOP 30 signals by stimulated-reporting contribution (large n drop %) ===")
    print(f"{'Drug':<30} {'Reaction':<35} {'n_orig':>6} {'n_filt':>6} {'drop%':>6}")
    print("-" * 95)
    for d in deltas[:30]:
        print(f"{d['drug'][:29]:<30} {d['reaction'][:34]:<35} {d['n_orig']:>6} {d['n_filtered']:>6} {d['n_drop_pct']:>6.1f}%")

    with open(OUT_DIR / "stimulated_impact.json", "w") as f:
        json.dump(deltas, f, indent=2)
    print(f"\nSaved stimulated-impact analysis to {OUT_DIR}/stimulated_impact.json")

if __name__ == "__main__":
    main()
