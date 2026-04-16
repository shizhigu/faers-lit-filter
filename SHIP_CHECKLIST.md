# Ship Checklist — Before Zenodo Upload

Before uploading to Zenodo, **you must replace the following placeholders** across the repo. Search each file for `REPLACE` to find them all.

## 1. Personal identity (5 minutes)

Global find & replace:
- `REPLACE WITH YOUR NAME` → your full name (legal name recommended)
- `REPLACE WITH YOUR EMAIL` → your email
- `[Your Name]`, `[Surname]`, `[Given Name]`, `[YOUR NAME]` → your name
- `[your email]`, `you@example.com` → your email
- `REPLACE/faers-lit-filter` → `yourgithubusername/faers-lit-filter` (if you create GitHub repo)

### Files requiring edits:
- `README.md` (multiple `REPLACE` in URLs)
- `CITATION.cff` (ORCID, names)
- `pyproject.toml` (authors, URLs)
- `paper/main.tex` (author block, email)
- `CONTRIBUTING.md` (email at bottom)
- `CHANGELOG.md` (no edits needed)

## 2. ORCID registration (5 minutes, optional but recommended)

- Go to https://orcid.org/register
- Sign up with any email (free)
- Copy the 16-digit ORCID ID (format `0000-0000-0000-0000`)
- Replace `0000-0000-0000-0000` in:
  - `CITATION.cff`
  - `paper/main.tex`

ORCID is what scientific papers use to identify authors uniquely. Takes 5 min to create.

## 3. Zenodo DOI placeholder (auto-generated after upload)

- `10.5281/zenodo.xxxxxxx` will be replaced by a real DOI after Zenodo mints one at upload.
- Once you get the DOI, run another global find-replace to embed it in:
  - `README.md` (badge + citation block)
  - `CITATION.cff`
  - `pyproject.toml`
  - `paper/main.tex` (Data Availability section)

## 4. Paper revision recommendations (from peer-review simulation)

The paper compiled and looks professional, but a simulated PDS reviewer flagged items you may want to address before formal journal submission (Zenodo upload does NOT require these fixes):

### High priority:
- [ ] The control-group n=100 matching criteria are described but not individually listed. Consider adding a supplementary table.
- [ ] The 46 JPML MDL → FAERS ingredient mapping should be provided as Supplementary Table S1 (currently referenced but not in repo).
- [ ] Figure 4 mentions numerical PRR values; consider also including the raw 2×2 cell counts in a supplementary table.

### Medium priority:
- [ ] Add a paragraph in §4 "Implications for practice" explicitly stating: "the filter does not establish that plaintiff-reported events are false or that named drugs are safe."
- [ ] Disclose whether the author has any short positions, expert witness engagements, or consulting relationships with plaintiff/defense firms for any named drug.

### Low priority:
- [ ] Expand references from current 13 to ~25-30 to strengthen lit review at peer-review time (not required for Zenodo preprint).

## 5. Before uploading to Zenodo

1. Review and fix placeholders (#1-3 above).
2. Optionally address #4 recommendations (Zenodo does not require; peer-review journal would).
3. Create a ZIP of the entire `faers-lit-filter/` directory
4. Go to https://zenodo.org/uploads/new
5. Upload type: "Publication → Preprint"
6. Fill metadata from `CITATION.cff` contents
7. Attach the ZIP
8. Add paper PDF (`paper/main.pdf`) as a separate file
9. Publish
10. Copy the minted DOI back into repo files (#3 above)
11. If creating GitHub repo: push with the final DOI embedded

## 6. Post-upload

1. Add the Zenodo DOI badge to your LinkedIn / resume
2. Consider Twitter/X thread announcing (tag @pharmacoepi_twitter, @adamfeuerstein)
3. Consider submitting to Drug Safety (Springer) or Pharmacoepidemiology and Drug Safety (Wiley) for peer review — see `docs/FAQ.md` "Which journal?" section
4. Monitor Zenodo for views/downloads (first indicator of reach)

## 7. What this does NOT commit you to

- Nothing. You can retract the Zenodo upload at any time.
- The preprint does not prevent you from submitting to a peer-review journal (most journals accept preprints).
- You are not obligated to maintain the code after upload.

---

**Time estimate to ship**: 30-45 minutes for placeholder fixes + Zenodo upload. That's it.
