"""Unit tests for ClinicalTrials.gov audit tool (offline where possible)."""
import pytest
from unittest.mock import patch, MagicMock

from src.analysis.clinicaltrials_audit import (
    extract_risk_factors,
    suspicious_pattern_heuristics,
)


SAMPLE_TRIAL = {
    "hasResults": True,
    "protocolSection": {
        "identificationModule": {"nctId": "NCT00000001"},
        "statusModule": {
            "overallStatus": "COMPLETED",
            "lastUpdatePostDateStruct": {"date": "2025-12-01"},
            "primaryCompletionDateStruct": {"date": "2024-06-15"},
        },
        "designModule": {
            "phases": ["PHASE3"],
            "enrollmentInfo": {"count": 500, "type": "ACTUAL"},
        },
        "outcomesModule": {
            "primaryOutcomes": [
                {"measure": "Overall survival", "timeFrame": "12 months"}
            ]
        },
        "sponsorCollaboratorsModule": {
            "leadSponsor": {"name": "Test Pharma Inc"},
            "responsibleParty": {"type": "SPONSOR"},
        },
    },
}


class TestExtractRiskFactors:
    def test_basic_extraction(self):
        risks = extract_risk_factors(SAMPLE_TRIAL)
        assert risks["overall_status"] == "COMPLETED"
        assert risks["phase"] == ["PHASE3"]
        assert risks["enrollment_actual"] == 500
        assert risks["n_primary_outcomes"] == 1
        assert risks["lead_sponsor"] == "Test Pharma Inc"
        assert risks["has_posted_results"] is True

    def test_empty_trial_record(self):
        risks = extract_risk_factors({})
        assert risks["overall_status"] is None
        assert risks["n_primary_outcomes"] == 0


class TestHeuristics:
    def test_no_history_flagged(self):
        flags = suspicious_pattern_heuristics(SAMPLE_TRIAL, [])
        assert any("HISTORY UNAVAILABLE" in f for f in flags)

    def test_with_history_placeholder(self):
        # Current implementation returns empty when history is present
        # but heuristics are unimplemented (documented as NotImplementedError
        # placeholder). This test guards against hallucinated positives.
        flags = suspicious_pattern_heuristics(SAMPLE_TRIAL, [{"version": 1}])
        assert len(flags) == 0, "should not invent flags without real heuristic implementation"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
