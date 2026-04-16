# Methodology

## 1. Data pipeline overview

```
Raw FAERS quarterly ZIPs (44 quarters, ~3 GB compressed)
       │
       ├─► extract to ASCII dollar-delimited
       │
       ├─► DEMO + DRUG + REAC + RPSR + OUTC + THER + INDI
       │
       ├─► caseid deduplication (keep latest caseversion + fda_dt)
       │
       ├─► stimulated-reporting blacklist construction
       │     └─► occp_cod='LW' OR rpsr_cod='LIT'  → 530,165 primaryids
       │
       ├─► drug normalization (split combinations, strip salt suffixes)
       │
       ├─► PRR/ROR/IC025 computation before and after filter
       │
       └─► per-pair n-drop-percentage, Wilcoxon test, forest plots
```

## 2. Field references

| FAERS file | Field | Meaning | Values of interest |
|------------|-------|---------|--------------------|
| DEMO | `primaryid` | Report ID (changes between versions) | — |
| DEMO | `caseid` | Case ID (stable across versions) | deduplication key |
| DEMO | `caseversion` | Version number | keep latest |
| DEMO | `fda_dt` | FDA date received | tiebreaker |
| DEMO | `occp_cod` | Reporter occupation | **`LW` = lawyer** |
| RPSR | `rpsr_cod` | Report source | **`LIT` = literature/solicitation** |
| DRUG | `role_cod` | Drug role | `PS` = primary suspect |
| DRUG | `prod_ai` | Active ingredient | preferred over `drugname` |
| REAC | `pt` | MedDRA Preferred Term | reaction identifier |

## 3. PRR computation (Haldane-Anscombe corrected)

For each (drug, reaction) pair with `n ≥ 3`:

```
     a/(a+b)
PRR = -------
     c/(c+d)
```

Where:
- `a` = reports with drug + reaction
- `b` = reports with drug, other reaction
- `c` = reports without drug, with reaction
- `d` = reports without drug, without reaction

If any cell is 0, apply Haldane-Anscombe 0.5 correction (add 0.5 to all cells).

95% CI for log(PRR) via Wald interval:
```
SE = sqrt(1/a - 1/(a+b) + 1/c - 1/(c+d))
log(PRR) ± 1.96 × SE
```

## 4. Why the two-field filter works

Stimulated reporting in FAERS flows through two distinct channels:

1. **Lawyer-reporter** (`occp_cod='LW'`): law-firm staff directly submit reports on behalf of clients claiming injury. This is the dominant channel, contributing 524,456 primaryids.

2. **Literature/solicitation** (`rpsr_cod='LIT'`): reports derived from litigation-associated literature, including plaintiff-expert-witness case reports, MDL discovery documents, or law-firm-commissioned case series. This is a smaller but distinct channel, contributing 5,709 primaryids.

The two criteria have near-zero overlap, indicating they capture two genuinely different submission pathways. Direct submission by non-lawyer consumers who learn of alleged risks through law-firm advertising is *not* captured by either field and remains an un-filtered source of bias.

## 5. Specificity: why non-litigated drugs are preserved

The filter should NOT remove reports for drugs without active litigation. Empirically, for 100 randomly-sampled non-litigated drug-reaction pairs with n ≥ 100 in the raw data, the median drop after filter was 0.2% (IQR 0.0–1.1%).

Compare the Wilcoxon signed-rank test: litigated (n=46) vs non-litigated (n=100), W = 4,600, p < 0.001.

This specificity result is what qualifies the filter as safe for universal deployment: applying it does not corrupt analyses of drugs where stimulated reporting is not a concern.

## 6. Limitations — what the filter does not do

- **Does not capture consumer-via-attorney-website reports.** If a consumer reports via a website operated by a law firm but submits as an individual consumer (no `LW` / `LIT` flag), the report evades this filter.
- **Does not address advocacy-group reporting cascades.** Patient-advocacy-group-driven reporting campaigns (e.g., after media coverage) are not law-firm-sourced but share structural properties with stimulated reporting.
- **Does not address social-media reporting waves.** TikTok/Reddit-driven reporting campaigns for specific adverse-event types on specific drugs may look like stimulated reporting but are missed.
- **Cannot be validated against a gold standard.** There is no public roster of "this report came from a plaintiff law firm." The filter is validated by (a) its specificity on non-litigated drugs, (b) its alignment with JPML MDL status, and (c) biological plausibility that lawyer-reporter flags identify lawyer reports.
