"""
Phase 12: Full-universe scan of 221K filtered signals for novel leads.

Goal: Find signals like PALBOCICLIB + SECOND PRIMARY MALIGNANCY
- Not in JPML MDL drugs
- Not obvious noise/device/admin
- Not stimulated (already filtered)
- Big manufacturer (revenue ≥$5B preferred)
- Clinical plausibility (serious outcome category)
"""

import json
import re
from pathlib import Path
from collections import defaultdict

DATA_DIR = Path("/Users/gushizhi/algo-discovery/data")

# Load JPML exclusion
mdl = json.load(open(DATA_DIR / "active_mdl_drugs.json"))
EXCLUDED_DRUGS = set(mdl["excluded_drugs_generic"])
EXCLUDED_PATTERNS = mdl["excluded_devices_by_name_pattern"]

# Extended exclusion - state-court drugs + cascade
EXCLUDED_DRUGS |= {
    "TENOFOVIR DISOPROXIL", "TENOFOVIR", "EMTRICITABINE", "EFAVIRENZ", "RILPIVIRINE",
    "ELVITEGRAVIR", "COBICISTAT",  # entire ARV class caught in Truvada cascade
    "RISPERIDONE", "FINASTERIDE", "ESKETAMINE",
    "LEVONORGESTREL", "DROSPIRENONE", "ETONOGESTREL",
    "ETHINYL ESTRADIOL", "NORELGESTROMIN", "COPPER",
    "NIRMATRELVIR", "RITONAVIR",  # Paxlovid
    "METFORMIN",  # generic, low value
}

# Known labeled/trivial reaction patterns
EXCLUDED_REACTIONS = {
    "DRUG INEFFECTIVE", "OFF LABEL USE", "PRODUCT DOSE OMISSION ISSUE",
    "PRODUCT USE IN UNAPPROVED INDICATION", "DRUG EXPOSURE DURING PREGNANCY",
    "NO ADVERSE EVENT", "INCORRECT DOSE ADMINISTERED",
    "DEATH", "CONDITION AGGRAVATED", "DISEASE PROGRESSION",
    "NEOPLASM PROGRESSION", "DISEASE RECURRENCE",
    "NAUSEA", "VOMITING", "DIARRHOEA", "HEADACHE", "DIZZINESS",
    "FATIGUE", "ASTHENIA", "PAIN", "PRURITUS", "RASH",
    "ABDOMINAL PAIN", "CONSTIPATION", "DYSPEPSIA",
    "INSOMNIA", "SOMNOLENCE", "MYALGIA", "ARTHRALGIA",
    "PYREXIA", "HYPERHIDROSIS", "MALAISE", "TREMOR",
    "INFLAMMATION", "EDEMA", "SWELLING",
    "FALL", "SYNCOPE", "INJURY",
    "DRUG INTERACTION", "ADVERSE EVENT", "ADVERSE DRUG REACTION",
    "OVERDOSE", "INTENTIONAL OVERDOSE", "ACCIDENTAL OVERDOSE",
    "POISONING", "SUICIDE", "SUICIDAL IDEATION",
    "DRUG ABUSE", "DEPENDENCE", "WITHDRAWAL SYNDROME",
    "MATERNAL EXPOSURE DURING PREGNANCY", "EXPOSURE DURING PREGNANCY",
    "FOETAL EXPOSURE DURING PREGNANCY", "EXPOSURE VIA BREAST MILK",
    "PREGNANCY",  # exposure not outcome (per critic)
    "OFF LABEL USE", "PRODUCT USE IN UNAPPROVED",
    "INCORRECT DOSE", "INCORRECT PRODUCT",
    "DRUG LEVEL BELOW", "DRUG LEVEL DECREASED", "DRUG LEVEL ABOVE",
    "DRUG LEVEL INCREASED",
    "RECALLED PRODUCT", "CONTAMINATED PRODUCT", "DEFECTIVE PRODUCT",
    "INFUSION RELATED REACTION",  # labeled for most biologics
    "INJECTION SITE PAIN", "INJECTION SITE REACTION",
    "ILLNESS", "SYMPTOM", "HOSPITALISATION", "UNEVALUABLE EVENT",
    "ILL-DEFINED DISORDER",
    # Efficacy failure (not safety)
    "THERAPEUTIC RESPONSE SHORTENED", "THERAPEUTIC RESPONSE UNEXPECTED",
    "THERAPY INTERRUPTED", "TREATMENT FAILURE",
    "VIROLOGIC FAILURE", "PATHOGEN RESISTANCE",
    "LOSS OF THERAPEUTIC RESPONSE",
    "DRUG SPECIFIC ANTIBODY",
    # Monitoring labs
    "BLOOD PRESSURE INCREASED", "BLOOD PRESSURE DECREASED",
    "WEIGHT INCREASED", "WEIGHT DECREASED",
    "HEART RATE INCREASED", "HEART RATE DECREASED",
    "INTERNATIONAL NORMALISED RATIO",
    "BLOOD GLUCOSE INCREASED", "BLOOD GLUCOSE DECREASED",
    "HAEMOGLOBIN DECREASED", "PLATELET COUNT",
    "WHITE BLOOD CELL COUNT",
    "LDH INCREASED",
    # Device
    "DEVICE DIFFICULT TO USE", "DEVICE DEPOSIT ISSUE",
    "NO DEVICE MALFUNCTION", "DEVICE CONNECTION ISSUE",
    "DEVICE OPERATION ERROR", "DEVICE DAMAGE", "DEVICE BREAKAGE",
    "DEVICE LEAKAGE", "DEVICE STUCK", "DEVICE FAILURE",
    "MALFUNCTION", "DEVICE MALFUNCTION",
    "DEVICE INFORMATION OUTPUT ISSUE", "DEVICE USE ISSUE",
    "PRODUCT PHYSICAL", "ADMINISTRATION ERROR",
    "PRODUCT COMPLAINT", "PRODUCT USAGE",
    "SYRINGE ISSUE", "DOSAGE FORM",
}

# Severity keywords for serious signals that mass torts care about
SERIOUS_CATEGORIES = {
    "cancer": ["CARCINOMA", "MALIGNANT NEOPLASM", "MALIGNANCY", "LYMPHOMA",
               "LEUKAEMIA", "LEUKEMIA", "MELANOMA", "TUMOUR", "TUMOR", "SARCOMA",
               "SECOND PRIMARY"],
    "hepatic": ["HEPATIC FAILURE", "HEPATOTOXICITY", "LIVER FAILURE",
                "DRUG-INDUCED LIVER INJURY", "ACUTE HEPATIC", "CIRRHOSIS",
                "LIVER TRANSPLANT"],
    "renal": ["RENAL FAILURE", "ACUTE KIDNEY INJURY", "NEPHROTOXICITY",
              "KIDNEY FAILURE", "CHRONIC KIDNEY DISEASE", "NEPHROTIC",
              "GLOMERULONEPHRITIS", "TUBULAR NECROSIS"],
    "cardiac": ["MYOCARDIAL INFARCTION", "CARDIOMYOPATHY", "HEART FAILURE",
                "TORSADE", "QT PROLONGED", "VENTRICULAR TACHYCARDIA",
                "SUDDEN CARDIAC DEATH", "HEART BLOCK"],
    "neurological": ["STROKE", "CEREBRAL INFARCTION", "SEIZURE",
                     "ENCEPHALOPATHY", "PARALYSIS", "COMA",
                     "PERIPHERAL NEUROPATHY", "GUILLAIN-BARRE",
                     "OPTIC NEURITIS", "CRANIAL NERVE", "DEMYELINATION",
                     "MENINGITIS", "ENCEPHALITIS", "MYELITIS"],
    "permanent_disability": ["DEAFNESS PERMANENT", "BLINDNESS",
                             "VISION LOSS", "HEARING LOSS",
                             "MACULOPATHY", "OPTIC NEURITIS"],
    "hematologic": ["AGRANULOCYTOSIS", "APLASTIC ANAEMIA",
                    "PANCYTOPENIA", "NEUTROPENIA FEBRILE",
                    "THROMBOTIC THROMBOCYTOPENIC PURPURA"],
    "thromboembolic": ["PULMONARY EMBOLISM", "DEEP VEIN THROMBOSIS",
                       "STROKE", "MYOCARDIAL INFARCTION",
                       "THROMBOTIC EVENT"],
    "reproductive": ["BIRTH DEFECT", "CONGENITAL", "TERATOGENIC",
                     "STILLBIRTH", "FOETAL DEATH", "ABORTION SPONTANEOUS",
                     "PREMATURE BIRTH", "CONGENITAL ANOMALY"],
    "skin_severe": ["STEVENS-JOHNSON", "TOXIC EPIDERMAL NECROLYSIS",
                    "DRESS", "ERYTHEMA MULTIFORME", "ANGIOEDEMA",
                    "ANAPHYLACTIC", "ANAPHYLAXIS"],
    "rhabdomyolysis": ["RHABDOMYOLYSIS", "MUSCLE NECROSIS"],
    "psychiatric_severe": ["COMPLETED SUICIDE", "PSYCHOSIS", "HOMICIDAL"],
}

def classify_severity(reaction):
    for cat, keywords in SERIOUS_CATEGORIES.items():
        if any(kw in reaction for kw in keywords):
            return cat
    return None

def should_exclude_drug(drug):
    if drug in EXCLUDED_DRUGS:
        return True
    for pat in EXCLUDED_PATTERNS:
        if pat in drug:
            return True
    return False

def should_exclude_reaction(reaction):
    if reaction in EXCLUDED_REACTIONS:
        return True
    for p in ["DEVICE", "SYRINGE", "INJECTION SITE", "APPLICATION SITE",
              "INFUSION SITE", "INSTILLATION SITE",
              "PRODUCT ADMINISTRATION", "PRODUCT PREPARATION",
              "OFF LABEL", "ADHERENCE", "UNDERDOSE", "EXTRA DOSE",
              "DRUG DELIVERY", "DRUG DEPENDENCE"]:
        if p in reaction:
            return True
    return False

def main():
    # Load
    with open(DATA_DIR / "signals_no_stimulated.json") as f:
        signals = json.load(f)
    with open(DATA_DIR / "drug_manufacturer_map_v2.json") as f:
        drug_mfr = json.load(f)
    with open(DATA_DIR / "stimulated_impact.json") as f:
        stim_impact = json.load(f)

    # Build impact lookup — only keep signals NOT heavily stimulated
    impact_map = {(d["drug"], d["reaction"]): d["n_drop_pct"] for d in stim_impact}

    print(f"Total filtered signals: {len(signals):,}")

    # Filter chain
    step1 = [s for s in signals if not should_exclude_drug(s["drug"])]
    print(f"After JPML+cascade drug exclusion: {len(step1):,}")

    step2 = [s for s in step1 if not should_exclude_reaction(s["reaction"])]
    print(f"After reaction noise exclusion: {len(step2):,}")

    # Strength: PRR_CI_low >= 3, n >= 50
    step3 = []
    for s in step2:
        if s.get("ci_low") and s["ci_low"] >= 3.0 and s["a"] >= 50:
            step3.append(s)
    print(f"After strength filter: {len(step3):,}")

    # Severity tag
    for s in step3:
        s["severity"] = classify_severity(s["reaction"])

    # Also tag stimulated-drop percentage
    for s in step3:
        pct = impact_map.get((s["drug"], s["reaction"]))
        s["stim_drop_pct"] = pct

    # Filter to SERIOUS signals with manageable stim drop (<30%)
    serious = [s for s in step3
               if s["severity"] is not None
               and (s.get("stim_drop_pct") is None or s["stim_drop_pct"] < 30)]
    print(f"Severe + not stimulated-driven: {len(serious):,}")

    # Rank by IC025 * log(n)
    import math
    for s in serious:
        s["score"] = round(s["prr"] * math.log(max(s["a"], 2)), 2)
    serious.sort(key=lambda x: x["score"], reverse=True)

    # Save
    with open(DATA_DIR / "novel_candidates_v2.json", "w") as f:
        json.dump(serious, f, indent=2)

    print(f"\n=== TOP 60 NOVEL SEVERE CANDIDATES (post-all-filters) ===")
    print(f"{'Drug':<32} {'Reaction':<40} {'PRR':>7} {'n':>5} {'CI_low':>7} {'Stim%':>6} {'Severity':<15}")
    print("-" * 128)
    for s in serious[:60]:
        stim = f"{s['stim_drop_pct']:.0f}%" if s['stim_drop_pct'] is not None else "?"
        print(f"{s['drug'][:31]:<32} {s['reaction'][:39]:<40} {s['prr']:>7.1f} {s['a']:>5} {s.get('ci_low',0):>7.1f} {stim:>6} {s['severity']:<15}")

if __name__ == "__main__":
    main()
