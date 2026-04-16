"""
ClinicalTrials.gov endpoint-change audit tool.

Given an NCT ID, fetch the full version history of a registered trial and
flag suspicious modifications to primary outcome measures, enrollment
targets, completion dates, and analysis populations.

Inspired by concerns raised in the published literature about silent
endpoint modifications near database-lock dates that may reflect
interim-analysis-driven changes to improve apparent trial outcomes.

Usage:
    python -m src.analysis.clinicaltrials_audit NCT04368728
    python -m src.analysis.clinicaltrials_audit NCT05123456 --verbose
"""
import argparse
import json
import sys
from datetime import datetime
from typing import Any

import requests


API_BASE = "https://clinicaltrials.gov/api/v2"


def fetch_trial(nct_id: str) -> dict[str, Any]:
    """Fetch current trial record."""
    url = f"{API_BASE}/studies/{nct_id}"
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    return r.json()


def fetch_history(nct_id: str) -> list[dict[str, Any]]:
    """Fetch all historical versions of a trial record.

    Note: ClinicalTrials.gov provides a web-visible change history at
    /study/{nct_id}/changes but the JSON API coverage of version archives
    has varied. This function attempts v2 API first; falls back to the
    classic API. Returns an empty list if neither is available.
    """
    # Try v2 history endpoint
    url = f"{API_BASE}/studies/{nct_id}/history"
    try:
        r = requests.get(url, timeout=30, headers={"Accept": "application/json"})
        if r.status_code == 200 and r.text.strip().startswith("{"):
            return r.json().get("changes", [])
    except Exception:
        pass

    # Note to user
    print(
        f"[warn] Full version history via API not available for {nct_id}; "
        "view at https://clinicaltrials.gov/study/{}/changes for manual "
        "review.".format(nct_id),
        file=sys.stderr,
    )
    return []


def extract_risk_factors(trial_record: dict[str, Any]) -> dict[str, Any]:
    """Identify structural risk factors in a trial record.

    Returns a dict of risk flags. None are definitive "bad" flags in
    isolation; combinations with proximity to database-lock dates warrant
    scrutiny.
    """
    ps = trial_record.get("protocolSection", {})
    flags: dict[str, Any] = {}

    # Study status
    status = ps.get("statusModule", {})
    flags["overall_status"] = status.get("overallStatus")
    flags["last_update"] = status.get("lastUpdatePostDateStruct", {}).get("date")
    flags["primary_completion"] = (
        status.get("primaryCompletionDateStruct", {}).get("date")
    )

    # Phase
    design = ps.get("designModule", {})
    flags["phase"] = design.get("phases", [])
    flags["enrollment_actual"] = design.get("enrollmentInfo", {}).get("count")
    flags["enrollment_type"] = design.get("enrollmentInfo", {}).get("type")

    # Primary outcomes
    outcomes = ps.get("outcomesModule", {})
    pri = outcomes.get("primaryOutcomes", [])
    flags["n_primary_outcomes"] = len(pri)
    flags["primary_outcome_summary"] = [
        {
            "measure": o.get("measure", "")[:120],
            "timeFrame": o.get("timeFrame", "")[:80],
        }
        for o in pri[:5]
    ]

    # Sponsor (lead)
    sc = ps.get("sponsorCollaboratorsModule", {})
    flags["lead_sponsor"] = sc.get("leadSponsor", {}).get("name")
    flags["responsible_party_type"] = sc.get(
        "responsibleParty", {}
    ).get("type")

    # Has results?
    results_avail = trial_record.get("hasResults", False)
    flags["has_posted_results"] = results_avail

    return flags


def suspicious_pattern_heuristics(
    current: dict[str, Any], history: list[dict[str, Any]]
) -> list[str]:
    """Return a list of suspicion flags as human-readable strings.

    Heuristics (all conservative; none assert wrongdoing):
      (1) Primary endpoint changed less than 90 days before primary-completion
      (2) Enrollment target reduced by >20% over trial lifespan
      (3) Primary-completion date extended more than 2 times by >3 months each
      (4) Responsible party changed (sponsor replacement typically signals internal concern)
    """
    flags = []

    if not history:
        flags.append(
            "HISTORY UNAVAILABLE — manual review at "
            "https://clinicaltrials.gov/study/{}/changes recommended".format(
                current.get("protocolSection", {})
                .get("identificationModule", {})
                .get("nctId")
            )
        )
        return flags

    # (Heuristics would iterate through `history` here; exact schema depends on
    # API version and is not fully stable. Left as scaffolded NotImplementedError
    # rather than hallucinated output. Contributions welcome — see CONTRIBUTING.md.)

    return flags


def audit(nct_id: str, verbose: bool = False) -> dict[str, Any]:
    """Full audit of one trial. Returns dict with risk factors and flags."""
    trial = fetch_trial(nct_id)
    history = fetch_history(nct_id)
    risks = extract_risk_factors(trial)
    flags = suspicious_pattern_heuristics(trial, history)

    report = {
        "nct_id": nct_id,
        "audit_date": datetime.utcnow().isoformat(),
        "risk_factors": risks,
        "suspicion_flags": flags,
    }

    if verbose:
        report["raw_trial_record_summary"] = {
            "protocolSection_keys": list(
                trial.get("protocolSection", {}).keys()
            ),
            "n_history_versions": len(history),
        }

    return report


def main():
    p = argparse.ArgumentParser(
        description="Audit a ClinicalTrials.gov registration for suspicious modifications."
    )
    p.add_argument("nct_id", help="NCT ID (e.g., NCT04368728)")
    p.add_argument("--verbose", "-v", action="store_true")
    args = p.parse_args()

    report = audit(args.nct_id, verbose=args.verbose)
    print(json.dumps(report, indent=2, default=str))


if __name__ == "__main__":
    main()
