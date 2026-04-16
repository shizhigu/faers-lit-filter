"""Unit tests for the stimulated-reporting filter logic."""
import pytest


def is_stimulated_report(row):
    """Return True if row matches filter criteria."""
    return (row.get("occp_cod") == "LW") or (row.get("rpsr_cod") == "LIT")


class TestFilterLogic:
    def test_lawyer_reporter_flagged(self):
        assert is_stimulated_report({"occp_cod": "LW", "rpsr_cod": None})

    def test_litigation_source_flagged(self):
        assert is_stimulated_report({"occp_cod": "MD", "rpsr_cod": "LIT"})

    def test_both_fields_flagged(self):
        assert is_stimulated_report({"occp_cod": "LW", "rpsr_cod": "LIT"})

    def test_physician_not_flagged(self):
        assert not is_stimulated_report({"occp_cod": "MD", "rpsr_cod": "HP"})

    def test_pharmacist_not_flagged(self):
        assert not is_stimulated_report({"occp_cod": "PH", "rpsr_cod": "HP"})

    def test_consumer_not_flagged(self):
        assert not is_stimulated_report({"occp_cod": "CN", "rpsr_cod": "CSM"})

    def test_empty_row_not_flagged(self):
        assert not is_stimulated_report({})

    def test_none_values_not_flagged(self):
        assert not is_stimulated_report({"occp_cod": None, "rpsr_cod": None})


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
