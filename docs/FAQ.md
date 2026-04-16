# Frequently Asked Questions

## Why did you write this? Isn't stimulated reporting already a known problem?

The qualitative problem has been known since at least Weatherby et al. (2001). The specific FAERS fields that flag it (`rpsr_cod='LIT'`, `occp_cod='LW'`) have been public since FAERS was launched in 2012 (and in the legacy AERS system before that). What has not been done, to my knowledge, is:

1. A systematic, pre-registered quantitative application of these two fields as a filter
2. Quantification of the per-drug impact on PRR for drugs in active litigation
3. A validated demonstration that the filter is specific (does not over-remove)
4. A publicly available blacklist of 530,165 primaryids that can be re-applied to future analyses

This paper formalizes the filter and quantifies its impact. The contribution is implementation-level, not conceptual.

## Does this mean drugs like Tenofovir or Depo-Provera are actually safe?

No. This paper says nothing about the underlying safety of any specific drug. It quantifies how much of the published FAERS disproportionality evidence is driven by litigation cascades versus medical reporting. For drugs in active litigation, standard PRR estimates published in the literature are inflated by 1-2 orders of magnitude over the medical-reporting-only baseline.

The post-filter residual signal is still meaningful but should be evaluated on its own terms, not by the inflated raw PRR. A post-filter PRR of, say, 30 for Tenofovir + bone density is still a real signal that warrants clinical attention. It is not a 1,455-PRR alarm.

## Why should FDA adopt this filter?

Because it is:
- Computationally trivial (2 SQL-like filters on existing data)
- Uses only data that FDA already collects
- Has near-zero false-positive impact on non-litigated drugs
- Would substantially improve the signal-to-noise ratio of FDA's own pharmacovigilance workflows

If FDA does not adopt it, published FAERS analyses will continue to over-state signals for any drug in active litigation, contributing to a circular feedback loop: litigation drives reporting, reporting drives PRR, PRR citations drive more litigation.

## What about signals where plaintiff attorneys were right?

Vioxx, Fen-Phen, Pradaxa, and other plaintiff-vindicated cases all had underlying medical evidence independent of FAERS. Plaintiff attorneys did not "discover" these signals via FAERS; they amplified known signals. In none of these cases does the filter remove the signal entirely — only the cascade inflation above the medical baseline.

## Are you anti-plaintiff?

No. I am anti-double-counting.

Plaintiff-driven adverse-event reports are legitimate adverse events worth regulatory attention. But they should not then be counted as *independent* evidence of disproportionality — that is statistical double-counting. The two-field filter provides a clean way to separate independent medical reporting from litigation cascade. Each has its own legitimate use in regulatory decision-making, but they should not be conflated.

## Why not use Bayesian shrinkage (EBGM, IC025) instead?

We do report IC025 alongside PRR. The point is: Bayesian shrinkage reduces the magnitude of signals when reports are sparse, but it does not distinguish between "10 reports from 10 independent physicians" and "10 reports from 1 law firm." Both look like n=10 to the shrinkage prior. The two-field filter addresses that specific blind spot.

## What about reporting cultures (e.g., Nevro vs Abbott)?

A related but distinct question. Our filter addresses stimulated reporting *inflow*. It does not address differential *outflow* (i.e., whether one manufacturer files more MDR reports per actual event than another under mandatory reporting regulations 21 CFR 803). That is a separate compliance issue worth its own analysis.

## Does this affect non-US databases?

EudraVigilance (EMA) and VigiBase (WHO) have similar but not identical fields. Extending the filter to these databases requires identifying equivalent flags. A useful follow-on project.

## Who funded this?

No one. This is independent research, unfunded, no affiliation.

## How do I cite this?

See CITATION.cff in the repo root, or the citation block in README.md.

## Can I use your 530,165-primaryid blacklist in my own work?

Yes. It is regenerated from scratch each pipeline run against the latest FAERS snapshot. For reproducibility, you should regenerate it yourself; for convenience, we plan to release a versioned snapshot with each tagged release.

## What is the license?

Code: MIT. Documentation/paper: CC-BY-4.0. Blacklist: public-domain-derived (from FDA public data). See LICENSE file.
