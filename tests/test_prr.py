"""Unit tests for PRR and disproportionality metric computation."""
import math

import pytest


def compute_prr(a, b, c, d):
    """PRR with Haldane-Anscombe correction if any cell is 0."""
    if min(a, b, c, d) == 0:
        a, b, c, d = a + 0.5, b + 0.5, c + 0.5, d + 0.5
    return (a / (a + b)) / (c / (c + d))


def compute_chi2(a, b, c, d):
    """Pearson chi-squared (uncorrected)."""
    N = a + b + c + d
    num = N * (a * d - b * c) ** 2
    denom = (a + b) * (c + d) * (a + c) * (b + d)
    return num / denom if denom > 0 else float("inf")


def compute_ic(a, b, c, d):
    """Information component (BCPNN-simplified)."""
    N = a + b + c + d
    expected = (a + b) * (a + c) / N
    return math.log2(a / expected) if expected > 0 and a > 0 else None


class TestPRR:
    def test_no_signal(self):
        # a=10, b=90, c=10, d=90 → perfectly balanced → PRR=1
        assert abs(compute_prr(10, 90, 10, 90) - 1.0) < 0.01

    def test_strong_signal(self):
        # a=100, b=900, c=1, d=999 → strongly elevated
        prr = compute_prr(100, 900, 1, 999)
        assert prr > 50, f"Expected PRR >> 1, got {prr}"

    def test_haldane_correction_zero_c(self):
        # c=0 would divide-by-zero; Haldane correction handles
        prr = compute_prr(10, 90, 0, 100)
        assert prr > 0 and not math.isinf(prr)

    def test_haldane_correction_zero_a(self):
        # a=0 gives PRR=0 with correction
        prr = compute_prr(0, 100, 10, 90)
        assert prr >= 0
        assert prr < 0.1

    def test_prr_greater_than_one_for_real_signal(self):
        # Realistic: Depo-Provera + Meningioma post-filter
        # a=86, b=4344 (drug total 4430), c=699 (reaction total 785), d=4225201
        prr = compute_prr(86, 4344, 699, 4225201)
        assert prr > 100, f"Expected PRR > 100, got {prr}"


class TestChi2:
    def test_no_association(self):
        # Random, no association
        chi2 = compute_chi2(10, 90, 10, 90)
        assert chi2 < 1

    def test_strong_association(self):
        # Strong association → large chi2
        chi2 = compute_chi2(100, 10, 10, 100)
        assert chi2 > 100


class TestIC:
    def test_ic_zero_for_no_association(self):
        ic = compute_ic(10, 90, 10, 90)
        assert abs(ic) < 0.5

    def test_ic_positive_for_signal(self):
        ic = compute_ic(100, 10, 5, 1000)
        assert ic > 3

    def test_ic_handles_zero_expected(self):
        ic = compute_ic(0, 0, 0, 100)
        assert ic is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
