"""Unit tests for drug-name normalization."""
import re
import pytest


SALT_PATTERNS = [
    r"\s+HYDROCHLORIDE$", r"\s+HCL$", r"\s+SODIUM$", r"\s+POTASSIUM$",
    r"\s+CALCIUM$", r"\s+SULFATE$", r"\s+SULPHATE$", r"\s+MESYLATE$",
    r"\s+MALEATE$", r"\s+FUMARATE$", r"\s+TARTRATE$", r"\s+ACETATE$",
    r"\s+CITRATE$", r"\s+PHOSPHATE$", r"\s+CHLORIDE$", r"\s+BESYLATE$",
    r"\s+TOSYLATE$", r"\s+SUCCINATE$", r"\s+PAMOATE$",
    r"-[A-Z]{4}$",  # biosimilar suffix
]


def normalize_drug(name):
    if not name:
        return None
    n = name.strip().upper()
    for pat in SALT_PATTERNS:
        n = re.sub(pat, "", n)
    return n.strip()


def split_combination(drugname):
    if not drugname:
        return []
    return [p.strip() for p in drugname.split("\\") if p.strip()]


class TestNormalization:
    def test_strip_hydrochloride(self):
        assert normalize_drug("SERTRALINE HYDROCHLORIDE") == "SERTRALINE"

    def test_strip_sodium(self):
        assert normalize_drug("ALENDRONATE SODIUM") == "ALENDRONATE"

    def test_strip_mesylate(self):
        assert normalize_drug("DABIGATRAN ETEXILATE MESYLATE") == "DABIGATRAN ETEXILATE"

    def test_strip_biosimilar_suffix(self):
        assert normalize_drug("TEPROTUMUMAB-TRBW") == "TEPROTUMUMAB"

    def test_preserve_non_salt(self):
        assert normalize_drug("PALBOCICLIB") == "PALBOCICLIB"

    def test_lowercase_input(self):
        assert normalize_drug("ruxolitinib") == "RUXOLITINIB"

    def test_trailing_whitespace(self):
        assert normalize_drug("  FINASTERIDE  ") == "FINASTERIDE"

    def test_empty_input(self):
        assert normalize_drug("") is None

    def test_none_input(self):
        assert normalize_drug(None) is None


class TestCombinationSplit:
    def test_single_drug(self):
        assert split_combination("IVACAFTOR") == ["IVACAFTOR"]

    def test_trikafta(self):
        result = split_combination("ELEXACAFTOR\\TEZACAFTOR\\IVACAFTOR")
        assert result == ["ELEXACAFTOR", "TEZACAFTOR", "IVACAFTOR"]

    def test_tenofovir_combo(self):
        result = split_combination("EFAVIRENZ\\EMTRICITABINE\\TENOFOVIR DISOPROXIL FUMARATE")
        assert len(result) == 3
        assert "TENOFOVIR DISOPROXIL FUMARATE" in result

    def test_empty(self):
        assert split_combination("") == []

    def test_none(self):
        assert split_combination(None) == []

    def test_trailing_backslash(self):
        assert split_combination("DRUG1\\DRUG2\\") == ["DRUG1", "DRUG2"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
