# Changelog

All notable changes to this project will be documented here.

Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [1.0.0] — 2026-04-16

### Added
- First public release.
- Two-field stimulated-reporting filter (`rpsr_cod='LIT'` OR `occp_cod='LW'`).
- Complete FAERS 2015 Q1–2025 Q4 analysis pipeline (44 quarters, 15.2M caseid-deduplicated cases).
- Blacklist of 530,165 stimulated-reporting primaryids, regenerable from any FAERS snapshot.
- PRR/ROR/IC025 computation with Haldane-Anscombe correction.
- JPML active-MDL cross-reference (March 2026 baseline).
- 4 paper figures (filter composition, signal reduction, temporal trajectory, forest plot).
- LaTeX paper source (`paper/main.tex`).
- Jupyter notebook examples (planned for next release).
- Unit tests (planned for next release).
