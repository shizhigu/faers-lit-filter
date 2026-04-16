# Data Sources

All data used in this project is public and freely accessible. No proprietary data, no API keys, no subscriptions.

## Primary data: FAERS Quarterly Data Extract Files

**Source:** FDA FAERS Quarterly Data Extract page
**URL:** https://fis.fda.gov/extensions/FPD-QDE-FAERS/
**License:** U.S. government public data (no license required for academic/research use)
**Update frequency:** Quarterly

**File format:**
- ZIP archives containing dollar-delimited (`$`) ASCII text files
- Each quarter's archive contains: DEMO, DRUG, REAC, RPSR, OUTC, THER, INDI
- Plus supporting PDFs (Readme.pdf, FAQs.pdf, ASC_NTS.pdf)

**URL pattern:**
- 2013+ (FAERS format): `https://fis.fda.gov/content/Exports/faers_ascii_YYYYqN.zip`
- Pre-2013 (AERS format): `https://fis.fda.gov/content/Exports/aers_ascii_YYYYqN.zip`
- Note: capitalization of `Q` vs `q` varies; try both.

**Size:**
- Per quarter: ~50-80 MB compressed, ~300-500 MB extracted
- Full 2015-2025 (44 quarters): ~3 GB compressed, ~15 GB extracted

## Reference data: JPML active MDL list

**Source:** U.S. Judicial Panel on Multidistrict Litigation
**URL:** https://www.jpml.uscourts.gov/pending-mdls
**License:** U.S. government public data

Monthly PDF report titled "Distribution of Pending MDL Dockets by Actions Pending" published on the first business day of each month. Our reference snapshot: 2 March 2026.

## Reference data: FDA drug labels (for label-status verification)

**Source:** DailyMed / FDA Drugs@FDA
**URL:** https://dailymed.nlm.nih.gov/
**License:** Public

Used to verify whether a specific adverse reaction is already disclosed in a drug's current FDA-approved labeling (Warnings/Precautions or Adverse Reactions sections). This check prevents mis-classifying an already-disclosed signal as "novel."

## Reference data: SEC EDGAR XBRL filings (optional)

**Source:** SEC EDGAR Company Facts API
**URL:** https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json
**License:** Public

Used for pharmaceutical-manufacturer revenue / market-cap lookups when assessing commercial implications of a signal.

## Data we do NOT use

- No paid subscriptions (IQVIA, Clarivate, etc.)
- No hospital or claims data
- No proprietary pharmacovigilance databases
- No individual patient records
- No non-public MDR files

This restriction to public data is deliberate: it makes every result fully reproducible from scratch by anyone with a laptop and an internet connection.

## Reproducibility checklist

To regenerate all results:

1. Download FAERS 2015 Q1 – 2025 Q4 (`src/pipeline/phase01_download.py`)
2. Extract ASCII files locally
3. Run pipeline (`src/pipeline/core_pipeline.py`)
4. Apply stimulated-reporting filter (`src/pipeline/stimulated_filter.py`)
5. Compute disproportionality metrics
6. Regenerate figures (`src/plotting/make_figures.py`)

Total runtime on a laptop: approximately 60-90 minutes (most time is FAERS download and ASCII parsing).
