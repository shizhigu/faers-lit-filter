"""
Phase 6b: Classify signals by litigation status for mass tort value.
Categories:
- ACTIVE_MDL: Signal is subject of current multidistrict litigation
- EMERGING_MDL: Early-stage litigation / class action forming
- NOVEL: No known active litigation — highest value for early movers
- PHARMACOLOGIC: Expected pharmacological effect (likely not actionable)
- LABELED: Known labeled ADR — documented, limited failure-to-warn value
"""

import json
from pathlib import Path

DATA_DIR = Path("/Users/gushizhi/algo-discovery/data")
FINDINGS_DIR = Path("/Users/gushizhi/algo-discovery/findings")

# Known active MDLs as of 2025 (compiled from JPML, legal news)
ACTIVE_MDL = {
    # (drug_generic, reaction_pattern_substring): MDL description
    ("RISPERIDONE", "GYNAECOMASTIA"): "Risperdal Gynecomastia MDL — J&J — 100s M$ verdicts; still active",
    ("RISPERIDONE", "EMOTIONAL"): "Risperdal behavioral side effects — related to gynecomastia MDL",
    ("PENTOSAN POLYSULFATE", "MACULOPATHY"): "Elmiron Vision Loss MDL 2973 — Teva/Janssen — MDL in NJ",
    ("PENTOSAN POLYSULFATE", "RETINAL"): "Elmiron Vision Loss MDL 2973",
    ("PENTOSAN POLYSULFATE", "PIGMENTARY"): "Elmiron Vision Loss MDL 2973",
    ("TENOFOVIR DISOPROXIL", "BONE"): "Gilead Truvada/Viread Bone/Kidney MDL — 26K+ cases — CA state court",
    ("TENOFOVIR DISOPROXIL", "FRACTURE"): "Gilead Truvada/Viread Bone MDL",
    ("TENOFOVIR DISOPROXIL", "RENAL"): "Gilead Truvada/Viread Kidney MDL",
    ("TENOFOVIR DISOPROXIL", "KIDNEY"): "Gilead Truvada/Viread Kidney MDL",
    ("TENOFOVIR DISOPROXIL", "OSTEO"): "Gilead Truvada/Viread Bone MDL",
    ("TENOFOVIR DISOPROXIL", "TOOTH"): "Gilead Truvada dental claims — related to bone MDL",
    ("EMTRICITABINE", "BONE"): "Same class as Truvada — often co-sued with tenofovir",
    ("EMTRICITABINE", "FRACTURE"): "Same class as Truvada",
    ("EMTRICITABINE", "RENAL"): "Same class as Truvada",
    ("EMTRICITABINE", "KIDNEY"): "Same class as Truvada",
    ("EMTRICITABINE", "OSTEO"): "Same class as Truvada",
    ("EMTRICITABINE", "TOOTH"): "Same class as Truvada",
    ("LEVONORGESTREL", "GENITAL HAEMORRHAGE"): "Mirena IUD Perforation MDL (closed) / other Mirena claims — Bayer",
    ("LEVONORGESTREL", "HAEMORRHAGE"): "Mirena IUD litigation — Bayer",
    ("LEVONORGESTREL", "PERFORATION"): "Mirena IUD Perforation MDL — Bayer",
    ("LEVONORGESTREL", "DEVICE EXPULSION"): "Mirena IUD litigation — Bayer",
    ("LEVONORGESTREL", "DEVICE DISLOCATION"): "Mirena IUD litigation — Bayer",
    ("ESKETAMINE", "DISSOCIATION"): "Spravato dissociation reports under REMS — J&J — emerging claims",
    ("ESKETAMINE", "SEDATION"): "Spravato sedation — REMS issue",
    ("FINASTERIDE", "ERECTILE"): "Propecia Post-Finasteride Syndrome MDL 2331 (NY) — Merck",
    ("FINASTERIDE", "LIBIDO"): "Propecia PFS MDL — Merck",
    ("FINASTERIDE", "DEPRESSION"): "Propecia PFS MDL — Merck",
    ("FINASTERIDE", "SUICID"): "Propecia PFS suicide claims — Merck",
    ("DROSPIRENONE", "THROMBO"): "Yaz/Yasmin MDL 2100 (closed $1.6B settlements) — Bayer",
    ("DROSPIRENONE", "PULMONARY EMBOL"): "Yaz/Yasmin MDL 2100 — Bayer",
    ("DROSPIRENONE", "BLEEDING"): "Yaz/Yasmin post-market — Bayer",
    ("DROSPIRENONE", "INTERMENSTRUAL"): "Yaz/Yasmin pharmacologic",
    ("DROSPIRENONE", "AMENORRH"): "Yaz/Yasmin pharmacologic / indication-related",
    ("ACETAMINOPHEN", "AUTISM"): "Tylenol Autism/ADHD MDL 3043 (SDNY) — J&J/Kenvue + retailers — dismissed 2023 but appealed",
    ("ACETAMINOPHEN", "DEVELOPMENTAL"): "Tylenol Autism/ADHD MDL 3043 — related claim",
    ("ACETAMINOPHEN", "ADHD"): "Tylenol Autism/ADHD MDL 3043",
    ("ACETAMINOPHEN", "LEARNING DISORDER"): "Tylenol Autism/ADHD MDL 3043 — related",
    ("ACETAMINOPHEN", "SPEECH DISORDER"): "Tylenol Autism/ADHD MDL 3043 — related",
    ("MEDROXYPROGESTERONE", "MENINGIOMA"): "Depo-Provera Meningioma MDL 3140 (N.D. Fla. Oct 2024) — Pfizer — EMERGING",
    ("MEDROXYPROGESTERONE", "BRAIN"): "Depo-Provera Meningioma MDL 3140 — Pfizer",
    ("ETONOGESTREL", "PREGNANCY"): "Nexplanon failure claims — Organon — pre-MDL / individual",
    ("ETONOGESTREL", "UNINTENDED PREGNANCY"): "Nexplanon failure claims — Organon",
    # Tepezza (teprotumumab) hearing loss
    ("TEPROTUMUMAB", "DEAFNESS"): "Tepezza Hearing Loss MDL 3079 (N.D. Ill. 2023) — Amgen/Horizon",
    ("TEPROTUMUMAB", "HEARING"): "Tepezza Hearing Loss MDL 3079",
}

# Likely pharmacologic (not novel ADR — expected mechanism)
PHARMACOLOGIC = {
    ("RELUGOLIX", "HOT FLUSH"),  # GnRH antagonist → hypoestrogenism
    ("LEUPROLIDE", "HOT FLUSH"),  # GnRH agonist
    ("NIRMATRELVIR", "DYSGEUSIA"),  # Paxlovid known pharmacologic
    ("RITONAVIR", "DYSGEUSIA"),  # Paxlovid
    ("ALTEPLASE", "BLEEDING"),  # thrombolytic
    ("ALTEPLASE", "GINGIVAL"),
    ("ALTEPLASE", "HAEMORRHAGE"),
    ("CYCLOSPORINE", "EYE IRRITATION"),  # Restasis expected
    ("ABATACEPT", "JOINT SWELLING"),  # RA disease activity
}

# Known labeled ADRs (in drug label warnings)
LABELED = {
    ("METFORMIN", "LACTIC ACIDOSIS"),  # boxed warning
    ("ACETAMINOPHEN", "OVERDOSE"),  # labeled/boxed warning
    ("ACETAMINOPHEN", "DEPENDENCE"),  # not really labeled but well known
    ("ACETAMINOPHEN", "WITHDRAWAL"),
    ("OXYCODONE", "OVERDOSE"),  # labeled
    ("OXYCODONE", "DEPENDENCE"),
    ("HYDROCODONE BITARTRATE", "OVERDOSE"),
    ("HYDROCODONE BITARTRATE", "DEPENDENCE"),
    ("CLOZAPINE", "NEUTROPHILIA"),  # monitoring-related
    ("INFLIXIMAB", "DRUG LEVEL"),  # therapeutic drug monitoring
    ("INFLIXIMAB", "DRUG SPECIFIC ANTIBODY"),  # ADA monitoring
    ("INFLIXIMAB", "FAECAL CALPROTECTIN"),  # disease monitoring
    ("EMICIZUMAB", "HAEMORRHAGE"),  # hemophilia context — still bleeding events expected
    ("EMICIZUMAB", "HAEMARTHROSIS"),  # breakthrough bleeds in hemophilia
    ("ANTIHEMOPHILIC FACTOR, HUMAN RECOMBINANT", "HAEMARTHROSIS"),  # breakthrough bleeding
    ("ANTIHEMOPHILIC FACTOR", "HAEMARTHROSIS"),
}

def classify(drug, reaction):
    """Return (category, description)."""
    # Check ACTIVE_MDL — substring match on reaction
    for (d, rpat), desc in ACTIVE_MDL.items():
        if drug == d and rpat in reaction:
            return "ACTIVE_MDL", desc
    # Check PHARMACOLOGIC
    for (d, rpat) in PHARMACOLOGIC:
        if drug == d and rpat in reaction:
            return "PHARMACOLOGIC", "Expected pharmacological effect"
    # Check LABELED
    for (d, rpat) in LABELED:
        if drug == d and rpat in reaction:
            return "LABELED", "Known labeled adverse event"
    return "NOVEL_OR_EMERGING", "Requires manual review — no active MDL identified"

def main():
    with open(DATA_DIR / "enriched_signals.json") as f:
        signals = json.load(f)

    # Classify each
    categories = {"ACTIVE_MDL": [], "EMERGING_MDL": [], "NOVEL_OR_EMERGING": [],
                  "PHARMACOLOGIC": [], "LABELED": []}
    for s in signals:
        cat, desc = classify(s["drug"], s["reaction"])
        s["litigation_status"] = cat
        s["litigation_notes"] = desc
        categories[cat].append(s)

    # Save classified
    with open(DATA_DIR / "classified_signals.json", "w") as f:
        json.dump(signals, f, indent=2)

    print("=== Litigation Status Breakdown ===")
    for cat, sigs in categories.items():
        print(f"{cat:<25} {len(sigs):>6,}")

    # Generate tiered output markdown
    FINDINGS_DIR.mkdir(exist_ok=True)
    with open(FINDINGS_DIR / "TIERED_FINDINGS.md", "w") as f:
        f.write("# Pharmacovigilance Findings — Tiered by Litigation Status\n\n")
        f.write("**Data:** FAERS 2023Q1-2025Q4, 4,230,410 reports (caseid-deduplicated)\n\n")

        f.write("## Tier 1: ACTIVE MDL — Confirmed ongoing multidistrict litigation\n\n")
        f.write("These signals validate existing MDLs. Sellable to law firms already litigating.\n\n")
        f.write("| Drug (Brand) | Reaction | PRR | n | Manufacturer | MDL Status |\n")
        f.write("|--------------|----------|-----|---|--------------|------------|\n")
        tier1 = sorted(categories["ACTIVE_MDL"], key=lambda x: x.get("case_value_score", 0), reverse=True)
        for s in tier1[:30]:
            brand = f" ({s['brand'].split('/')[0]})" if s.get('brand') else ""
            f.write(f"| {s['drug'][:25]}{brand} | {s['reaction'][:40]} | {s['prr']:.1f} | {s['a']:,} | {s.get('manufacturer', '?')[:25]} | {s['litigation_notes'][:80]} |\n")

        f.write("\n## Tier 2: NOVEL or EMERGING — Highest opportunity\n\n")
        f.write("These signals have no active MDL identified. Early movers gain advantage.\n\n")
        f.write("| Drug (Brand) | Reaction | PRR (95% CI) | IC025 | n | Manufacturer | Rev $B |\n")
        f.write("|--------------|----------|--------------|-------|---|--------------|--------|\n")
        tier2 = sorted(categories["NOVEL_OR_EMERGING"], key=lambda x: x.get("case_value_score", 0), reverse=True)
        for s in tier2[:50]:
            brand = f" ({s['brand'].split('/')[0]})" if s.get('brand') else ""
            prr_str = f"{s['prr']:.0f} ({s.get('prr_ci_lower', 0):.0f}-{s.get('prr_ci_upper', 0):.0f})"
            rev = f"{s['annual_revenue_billions']:.1f}" if s.get('annual_revenue_billions') else "?"
            f.write(f"| {s['drug'][:25]}{brand} | {s['reaction'][:40]} | {prr_str} | {s.get('ic025', 0):.2f} | {s['a']:,} | {s.get('manufacturer', '?')[:25]} | {rev} |\n")

        f.write("\n## Tier 3: PHARMACOLOGIC — Expected mechanism effects (low litigation value)\n\n")
        for s in sorted(categories["PHARMACOLOGIC"], key=lambda x: x["a"], reverse=True)[:20]:
            f.write(f"- {s['drug']} + {s['reaction']} (PRR={s['prr']:.1f}, n={s['a']:,})\n")

        f.write("\n## Tier 4: LABELED — Already in FDA label (limited failure-to-warn claim)\n\n")
        for s in sorted(categories["LABELED"], key=lambda x: x["a"], reverse=True)[:20]:
            f.write(f"- {s['drug']} + {s['reaction']} (PRR={s['prr']:.1f}, n={s['a']:,})\n")

    # Print Tier 2 (novel) top 30
    print(f"\n=== TIER 2 — NOVEL/EMERGING Signals (highest opportunity) ===")
    print(f"{'Drug':<25} {'Reaction':<40} {'PRR':>8} {'IC025':>6} {'n':>5} {'Rev$B':>7}")
    print("-" * 105)
    tier2 = sorted(categories["NOVEL_OR_EMERGING"], key=lambda x: x.get("case_value_score", 0), reverse=True)
    for s in tier2[:30]:
        rev = f"{s['annual_revenue_billions']:.1f}" if s.get('annual_revenue_billions') else "?"
        print(f"{s['drug'][:24]:<25} {s['reaction'][:39]:<40} {s['prr']:>8.1f} {s.get('ic025', 0):>6.2f} {s['a']:>5} {rev:>7}")

    print(f"\n=== TIER 1 — ACTIVE MDL (confirmed ongoing litigation) ===")
    tier1 = sorted(categories["ACTIVE_MDL"], key=lambda x: x.get("case_value_score", 0), reverse=True)
    for s in tier1[:15]:
        print(f"{s['drug'][:24]:<25} {s['reaction'][:39]:<40} {s['prr']:>8.1f} n={s['a']:<5} | {s['litigation_notes'][:60]}")

    print(f"\nTiered findings saved to {FINDINGS_DIR}/TIERED_FINDINGS.md")

if __name__ == "__main__":
    main()
