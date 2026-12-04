# Signal

**The agentic research arm of Stock Sense.**

Signal helps individuals identify financial changes worth investigating and inspect the evidence behind them. This focused prototype researches NVIDIA using a saved SEC filing, Python calculations, and Claude Haiku 4.5 through MIT Parley.

Built by Yara Alsinan for MIT 1.125. Final pilot updated December 3, 2026. Final presentation below; midpoint video retained as an archive.

## Product direction: from market move to a continuing investigation

Signal connects a historical market observation to company filing evidence, a research question, and the next filing review. Its purpose is an inspectable research record that can be revisited, rather than an unrestricted finance chatbot. The filing workspace currently supports NVIDIA only. Commercial value and analyst adoption have not been established.

### New research workspace

- **Ask your own question:** Claude can select a BM25 search tool that ranks exact excerpts across the full saved filing. Excerpts retain source IDs, source hashes, filing dates and text offsets. Ranking is not semantic verification or proof that every explanatory claim is supported.
- **Evidence explorer:** search the full report without any model request. The website and Python retrieval implementations were checked against the same queries.
- **Financial picture:** six metric cards, business/margin/per-share views, a descriptive change monitor and eight annual fiscal periods. Annual observations are selected by exact period and latest available filing as of August 26, 2026. Missing values are not estimated; historical EPS is omitted pending split-adjustment validation.
- **Stock Sense market context:** the original 33-company archive, January 4, 2021–September 18, 2026, with a price explorer, indexed peer comparisons, sectors, return/drawdown map, historical dip flags and retrospective 21-trading-day outcomes. These are historical prices, not live quotes or predictions. Market archive dates are distinct from filing dates. Methodology and corporate-action treatment are inherited, not independently revalidated for commercial use.
- **Research notebook:** a question, working hypothesis, supporting/contrary evidence, unknowns, next check and status, with revision history. The Python app stores notes in local SQLite and can link the original saved answer; the website stores notes only in the visitor's browser and supports JSON export. Neither version automatically verifies personal research notes.
- **Newer-report ingestion:** download a newer NVIDIA report from SEC or import its HTML/UTF-8 text together with NVIDIA submissions JSON. The app checks the company, accession metadata, form and report date, records hashes, and refuses to overwrite different text under an existing accession. Manual files are not independently authenticated against SEC.
- **Selected-report research:** imported reports use their own search-only agent context. The baseline calculation tool is not offered, avoiding accidental substitution of old numbers. Saved answers and exported briefs retain the selected report's date and accession. Importing a report does not recalculate the baseline financial charts.
- **Compare two filings:** inspect ranked excerpts for the same topic side by side and view candidate text differences. This is not full section alignment or verified disclosure-change detection: differences can arise from retrieval. No unsupported cross-period numerical growth is calculated.
- **Research briefs:** download the answer, applicable Python table, source quotations and limitations as a printable HTML file.

### Refresh and verification status

The original **Check SEC filings** action refreshes metadata only. **Download and import from SEC** attempts a document download, and the manual import is a fallback. The direct SEC metadata request still returned HTTP 403 during this upgrade. No successful live newer-report download is claimed. Ingestion, selected-report isolation and comparison were tested with explicitly synthetic temporary fixtures; a real newer filing still needs a user-run/import review. Earlier saved research and the validated August baseline are preserved.

A user-run live free-form customer-concentration question retrieved new full-report excerpts in three model requests. Its answer and issues are retained under `evaluation/full-filing-pilot/`. The prompt was subsequently tightened to distinguish reported disclosures from Python calculations and to limit absence claims to retrieved excerpts; those wording changes have not been live-retested. Earlier 12-task scores are not accuracy scores for this expanded toolset.

### Run optional website checks

The public site requires no build step. For code-only DOM checks (not visual browser verification), install a current Node.js/npm and run:

```bash
npm install
npm run test:web
```

These checks use a simulated DOM and local assets without external network requests, desktop screenshots or browser control. Python tests remain separate: `python -m unittest discover -s . -p 'test_*.py'`.

## Public interactive demo

[Open Signal in your browser](https://yara-alsinan.github.io/signal/)

Hosted on GitHub Pages; no installation or API key is needed. The website includes historical financial charts, full-filing keyword search, a browser-local notebook, Stock Sense market context, and four actual saved AI answers. It is clearly labeled as a recorded demo of the historical snapshot: it makes no model calls and does not update answers or data. The full Python application below additionally supports new AI answers, persistent local history, a notebook linked to saved research, and newer-report import/comparison.

The static site is in `docs/`; GitHub Pages publishes `main` → `/docs`. Its `data.json` contains only public financial inputs and saved research outputs, without credentials, request headers or private configuration. Public visitors do not share a writable SQLite history; browser notes are local to each visitor and are not synchronized. Updating the Python app does not automatically regenerate these recorded demo assets.

## Final video (3:45)

[Watch the final video on YouTube](https://youtu.be/uNXKYzOxLrs) · [Video file](video/Signal-Final.mp4) · [Transcript](video/Signal-Final-Transcript.txt) · [English subtitles](video/Signal-Final.srt)

The final walkthrough uses disclosed synthetic narration, implementation excerpts and actual screenshots of saved live results. It demonstrates a supported explanation, an honest unknown and persistent history. It reports development evaluation with its scope and limitations, including remaining interpretation errors and blocked automated SEC access. It is a narrated screenshot walkthrough, not a new live screen recording. The demonstrated implementation is commit `4d2c474`; the public GitHub Pages demo was added afterward as a separate presentation of recorded results.

| Time | Topic |
| --- | --- |
| 0:00 | Signal |
| 0:10 | Help people investigate financial changes |
| 0:41 | Architecture and public data |
| 1:02 | Code controls calculations and evidence |
| 1:25 | Demo: working interface |
| 1:41 | Demo: supported explanation |
| 1:59 | Demo: honest unknown |
| 2:21 | Demo: persistent history |
| 2:36 | Progress since midpoint |
| 2:57 | Development evaluation showed improvement |
| 3:20 | Demo: manual metadata workflow |
| 3:36 | A focused, inspectable research pilot |

## Midpoint video (archive)

[Watch or download the four-minute walkthrough](https://github.com/yara-alsinan/signal/raw/refs/heads/main/video/Signal-Midpoint.mp4) · [Video file](video/Signal-Midpoint.mp4) · [Transcript](video/Signal-Midpoint-Transcript.txt) · [English subtitles](video/Signal-Midpoint.srt)

The revised walkthrough separates midpoint goals and completed progress from remaining work. It covers the architecture, historical SEC dataset, code, actual app results, errors found during testing, changes made, and remaining limitations. It uses disclosed synthetic narration, actual app screenshots and shortened code excerpts; it is not a live screen recording.

| Time | Topic |
| --- | --- |
| 0:00 | Introduction and problem |
| 0:30 | Midpoint goal and completed progress |
| 0:45 | Architecture and dataset scope |
| 1:20 | Financial tool and agent-loop code |
| 2:20 | Actual app screenshots and results |
| 3:15 | Errors, fixes and evaluation status |
| 3:40 | Remaining work before the final |

## What works now

- Streamlit interface with financial charts, free-form questions and five research presets, including a supported management explanation and a question the retrieved passage cannot quantify.
- Exact filing, period, company and unit selection from saved SEC company facts.
- Python-calculated revenue, operating cash flow, operating income, net income, operating margin, EPS and diluted-share changes.
- A bounded AI tool loop: the model selects read-only financial and evidence tools, then produces a cited explanation.
- A separate facts table, AI interpretation, and expandable source evidence.
- Validation of curated evidence passages against source hashes and character locations.
- Persistent SQLite history, duplicate prevention and reopening answers without a new model call.
- Manual filing-metadata checks with an explicitly labeled JSON-import fallback when SEC blocks automated access.

The initial live run used both tools successfully through Parley. Subsequent live review found a share-unit error and unsupported explanations; Python now supplies exact share differences, and the interface separates computed facts from AI interpretation. See [live-review.md](live-review.md).

## Install and run

Requires Python 3.11 or newer. From this repository's folder:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open http://127.0.0.1:8501. The dashboard and calculations work without an AI key. No model request occurs when opening the page.

### Enable AI research

AI research requires an MIT Parley account with access to `claude-haiku-4-5` and available credits. This is not a universally free API.

Copy `.env.example` to `.env.local`, then edit that local plain-text file yourself:

```sh
cp .env.example .env.local
chmod 600 .env.local
```

Replace the placeholder with your own Parley key. Never commit, share or screenshot that file. It is excluded by `.gitignore`. Signal sends the key only in the authorization header to `https://parley.api.mit.edu/v1/chat/completions`; redirects are disabled. It is not placed in model prompts.

Click **Research NVIDIA** to make a live request. Each click can use credits: at most four model requests and six tool calls. Requests are not automatically retried. Completed answers and their source payloads are stored locally in SQLite (`.local/signal.sqlite3`). The local database is excluded from Git. Reopening saved research makes no model request. Identical question/answer/source combinations are deduplicated; changed answers are retained as separate records. Saved answers are labeled unreviewed.

To try the same research flow in Terminal:

```sh
python agent.py
```

## How it works

```text
Streamlit question → agent loop → Claude via MIT Parley
                          ↕ model-selected read-only tools
                  Python calculations / curated excerpts / full-filing search
                          ↓
         Python facts + AI explanation + source inspection
```

| File | Role |
| --- | --- |
| `app.py` | Interface, saved answer display and manual filing-metadata check |
| `history.py` | Local SQLite persistence and duplicate prevention |
| `filing_check.py` | Bounded SEC metadata request; never silently switches analysis filings |
| `agent.py` | Tool-calling loop, request limits and source-ID checks |
| `research_tools.py` | Financial comparison and validated evidence tools |
| `compare_nvidia.py` | Select facts by accession, dates and units; calculate changes |
| `fact_display.py` | Format financial-tool output independently of AI prose |
| `parley_client.py` | Fixed MIT endpoint and safe error handling |
| `extract_evidence.py` | Reproduce the known cash-flow passage extraction |
| `data/` | Public historical input snapshots |
| `evidence/` | Curated passage with provenance and validation metadata |

This uses an existing language model; no custom LLM is trained. The model chooses among three narrow tools: financial comparison, cash-flow evidence, and topic-specific profitability/EPS evidence. It does not autonomously browse the web or search the entire filing.

## Data and scope

The fixed historical NVIDIA 10-Q was filed August 26, 2026, accession `0001045810-26-000075`. Comparisons cover the six months ended July 27, 2025 and July 26, 2026. These are historical inputs, not a claim to use the latest filing.

- [SEC company-facts API](https://data.sec.gov/api/xbrl/companyfacts/CIK0001045810.json): financial facts; the online endpoint can change while the bundled snapshot stays fixed.
- [Original NVIDIA filing](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000075/nvda-20260726.htm): financial statements and management discussion.
- `data/nvidia-latest-10q.txt`: normalized saved filing text. The legacy filename means the report selected during initial exploration, not the latest available report.

API figures are in dollars, shares or dollars per share as indicated. The filing's financial statements may display millions; the code does not treat those as identical raw units. EPS growth uses reported rounded EPS. See [data/README.md](data/README.md) for provenance.

## History and manual filing checks

Completed research is saved automatically with its original answer, source payloads and UTC creation time. Use **Open saved answer** to reopen it across app restarts, without a model call. Changing the selected question does not rewrite earlier records. The app is a local single-user prototype; it is not a multi-user hosted account system.

**Check SEC filings** refreshes recent annual/quarterly filing metadata and saves the last successful result in SQLite. It displays filing and report dates and flags newer or same-day different accessions, including amendments. It does not download and activate a newer financial report or recompute its analysis. The August 26, 2026 research snapshot remains pinned and visible; saved answers preserve their original inputs.

Live verification from the development environment returned SEC HTTP 403 on December 2, 2026, and a subsequent declared-client diagnostic also returned 403. Therefore live metadata refresh is **not claimed as verified**. The app displays a clear access error and direct SEC link; the last successful check and saved research remain intact. Automated tests use labeled synthetic metadata to check the successful path, amendment flags, persistence and failure preservation. Those tests are not evidence of a live SEC refresh.

### Metadata import fallback and topic evidence

If SEC automated access is blocked, the interface links to the official submissions JSON. Download it through your browser, then use **Import filing metadata**. Inputs must be NVIDIA submissions JSON under 4 MB. The app labels imported metadata separately from live requests; download time and authenticity are not independently verified. Import time must not be presented as a fresh SEC publication date. Neither path activates a newer filing for financial analysis.

`get_topic_evidence` retrieves curated profitability (`E2`) or EPS (`E3`) excerpts. Each passage is checked against a saved source hash and character offsets. Profitability context includes gross-margin discussion and R&D expense drivers. EPS context includes Note 3 and the company's repurchase disclosure. These are management/filing disclosures, not independently proven causes or complete bridges. Historical saved answers remain unchanged and may contain earlier limitations.

The baseline and revision-1 scores were obtained **before** adding this topic evidence tool. They must not be presented as measured accuracy of the subsequent expanded toolset. Separate live UI review confirmed both new tools are used; remaining attribution and interpretation errors are recorded in `evaluation/topic-evidence-live-review.json`. Subsequent passage-label/instruction adjustments were not live-retested.

## Checks and evaluation

```sh
python -m unittest discover -s . -p 'test_*.py' -v
python compare_nvidia.py
```

Tests use public local inputs and simulated model responses; they do not load credentials or make AI requests. They cover reference figures, tool boundaries, source IDs, truncated answers, request caps and interface behavior, including older saved results. Passing tests does not establish that model interpretations are correct.

[evaluation.md](evaluation.md) contains 12 reference tasks and separate criteria for numerical accuracy, period/source accuracy, evidence support and interpretation. It is a development set, not a held-out benchmark. No general reliability or time-saving claim is made.

## Limitations and next steps

- One company, one historical filing and two six-month periods.
- Curated cash-flow, profitability and EPS excerpts. Gross-margin drivers do not fully decompose operating-margin changes, and reported repurchases do not reconcile the full weighted-average diluted share change.
- Source-ID checks confirm a source was returned, not that it supports every sentence. AI can still invent explanations or misstate relationships.
- No stock prices, valuation, automatic new-filing analysis or scheduled checks. History is now stored locally in SQLite.
- No buy/sell recommendations. Signal supports investigation; its usefulness and repeat use remain to be tested.

The 12-question baseline and matched ten-question rerun have been reviewed with Codex assistance; successes and failures are preserved in `evaluation/`. See `evaluation/baseline/review.json` and `evaluation/revision-1/review.json`. On the matched subset, numeric scores improved from 7/8 to 8/8, period/source scores from 7/9 to 9/9, and evidence/interpretation scores from 1/10 to 9/10. These are single-run development reviews, not independent human certification or held-out accuracy. Q07 remains flagged for overstatement; Q04/Q05 were not rerun. Broader retrieval, new-filing analysis and independent user evaluation remain future work.

## AI assistance

Developed interactively with Codex assistance for implementation, debugging, documentation and test design. Runtime explanations use Claude through MIT Parley. Yara selected the scope and reviewed live outputs; the repository documents remaining limitations rather than claiming full verification.
