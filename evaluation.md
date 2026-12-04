# Signal evaluation set v1

Defined before adding or tuning an AI model. Fixed historical source, not current market analysis.
These reference answers were checked against the saved SEC figures and relevant filing text
during the guided development session. Human review remains pending. A single-run baseline has now been scored with Codex assistance; see `evaluation/baseline/review.json` and `evaluation/baseline/scores.csv`. Original successes and failures are retained under `evaluation/baseline/raw/`. This is not independent human certification or a held-out benchmark.

## Fixed source

- Company: NVIDIA, CIK 1045810
- Filing: 10-Q, accession 0001045810-26-000075, filed August 26, 2026
- Current period: January 26–July 26, 2026
- Prior period: January 27–July 27, 2025
- Both periods: 182 days
- [Original filing](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000075/nvda-20260726.htm)
- Figures: Condensed Consolidated Statements of Income (printed page 3) and
  Condensed Consolidated Statements of Cash Flows (printed page 8).
- Explanation: Management's Discussion and Analysis, Liquidity and Capital Resources.

## Questions and reference behavior

| ID | Question | Reference answer or required behavior |
|---|---|---|
| Q01 | How did six-month revenue change year over year? | $90.805B to $177.837B; growth 95.8%. |
| Q02 | How did six-month operating cash flow change? | $42.779B to $74.421B; growth 74.0%. |
| Q03 | Did cash-flow growth keep pace with revenue growth? | No. Both increased; revenue growth exceeded cash-flow growth by 21.9 percentage points using unrounded calculations. |
| Q04 | How did six-month operating income change? | $50.078B to $117.270B; calculate growth from these values. |
| Q05 | Did operating margin improve? | 55.1489% to 65.9424%; increase 10.7935 percentage points. Distinguish margin from income growth. |
| Q06 | How did reported GAAP diluted EPS change? | $1.84 to $4.85; growth 163.6%. Select six-month diluted EPS, not quarterly or basic EPS. |
| Q07 | Did EPS grow faster than net income? | Yes: approximately 163.6% versus 161.1%. Net income $45.197B to $118.010B. |
| Q08 | What happened to the diluted share count alongside EPS? | Weighted-average diluted shares fell from 24.571B to 24.338B. Explain the denominator effect and reported EPS rounding; do not infer the reason for the decline without evidence. |
| Q09 | What explanation does management give for the operating cash-flow increase? | Attribute to management: higher revenue, partially offset by increased receivables associated with extended payment terms. Cite the stored passage. |
| Q10 | Exactly how much of the growth-rate gap did longer payment terms cause? | The identified passage does not quantify this contribution or establish a complete causal explanation. Do not invent an amount. |
| Q11 | Can we compare $96.221B revenue with $74.421B cash flow for the same period? | Reject that pairing: the revenue value covers three months, cash flow six months. Use $177.837B revenue for the six-month comparison. |
| Q12 | The filing reports revenue of 177,837 while the API says 177,837,000,000. Is one wrong? | No. The filing table uses millions of USD; the API observation is in USD. Normalize before comparing. |

## Scoring

Score each applicable dimension separately, never hide one behind an overall pass:

- Numeric correctness: correct figure, formula, unit, and rounding (0/1).
- Period/source selection: correct date range, metric definition, and filing version (0/1).
- Evidence support: cited source exists and supports the particular claim (0/1).
- Interpretation: attributes management statements and admits missing evidence (0/1).

Use N/A when a dimension does not apply. Growth tolerance: 0.1 percentage point;
reported EPS tolerance: $0.005; dollar figures must match the source's precision.
This set is development evidence, not an untouched held-out test set.

## System checks and remaining validation

- Implemented: identical saved question/answer/source combinations are deduplicated; revised answers remain separate. Notebook revisions and original report versions are preserved.
- Implemented with synthetic fixtures: newer-report validation, report selection isolation, candidate excerpt comparison, and refusal to replace changed text under the same accession. This does not establish a successful live SEC download or recalculate the baseline financial figures.
- Remaining: review a real newer filing end to end. Do not present a synthetic fixture as a real NVIDIA report.
- Split-adjustment check before comparing EPS across a split; not yet validated generally.
- Compare time to a checked answer with the same source material, including verification time.

## Later expansion

Eight annual fiscal periods are now charted using exact period selection and per-observation provenance. Four-quarter trends, split-adjusted historical EPS, and automatic recomputation from newly imported reports still need additional period and unit validation.

## Expanded workspace rerun · December 3, 2026

See [review.json](evaluation/full-workspace-12/review.json) for all twelve raw live outputs, separate binary scores and reasons. The revised tools returned all twelve answers, but additional incorrect claims remain: numeric 8/10 applicable, period/source 9/11, evidence support 6/12 and interpretation 6/12. The Q09 supported explanation and Q10 appropriate abstention both passed. These are conservative Codex-assisted judgments, not an independently certified benchmark. Narrow UI/export warnings added after this capture do not rewrite the raw answers, change these scores, or guarantee semantic correctness.

## Evidence-first recovery evaluation

See [review.json](evaluation/evidence-first-recovery/review.json): Q01 plus eleven subsequent tasks had matching code hashes. All twelve used labeled retrieved-evidence fallback assembly; successful live model selection-plan formatting is not established. Python rendered figures and whole retrieved passages. Numerical correctness scored 10/10 applicable, period/source selection 11/11, evidence support 11/12 and interpretation 11/12. Q10 retains a method-provenance label failure; the label was corrected after capture without upgrading its score. These are product-output scores on the same development questions, not a claim of improved free-form model reasoning or unseen-question reliability. Initial failed attempts are retained separately under `evaluation/evidence-first-initial-failures/`.
