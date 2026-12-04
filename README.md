# Signal

**The agentic research arm of Stock Sense.**

Signal helps individuals identify financial changes worth investigating and inspect the evidence behind them. This focused prototype researches NVIDIA using a saved SEC filing, Python calculations, and Claude Haiku 4.5 through MIT Parley. New research defaults to evidence-first answers: the model selects findings and whole passages, while Python renders the financial wording, exact quotations and source limits.

Built by Yara Alsinan for MIT 1.125. Final pilot updated December 3, 2026. Final presentation below; midpoint video retained as an archive.

## Product direction: from market move to a continuing investigation

Signal connects a historical market observation to company filing evidence, a research question, and the next filing review. Its purpose is an inspectable research record that can be revisited, rather than an unrestricted finance chatbot. The filing workspace currently supports NVIDIA only. Commercial value and analyst adoption have not been established.

### Local app: two connected tabs

**Research & evidence** contains new AI questions, source inspection, financial history, saved answers, the notebook and filing workspace. **Stock Sense** contains market charts and buttons to prepare an NVIDIA question or notebook draft. Switching tabs, charting, keyword search and drafting a note do not make AI requests. Only **Research NVIDIA** starts paid model requests.

### Research workspace

- **Ask your own question:** Claude can select a BM25 search tool that ranks exact excerpts across the full saved filing. Excerpts retain source IDs, source hashes, filing dates and text offsets. Ranking is not semantic verification or proof that every explanatory claim is supported.
- **Evidence explorer:** search the full report without any model request. The website and Python retrieval implementations were checked against the same queries.
- **Financial picture:** six metric cards, business/margin/per-share views, a descriptive change monitor and eight annual fiscal periods. Annual observations are selected by exact period and latest available filing as of August 26, 2026. Missing values are not estimated; historical EPS is omitted pending split-adjustment validation.
- **Stock Sense market context:** the original 33-company archive, January 4, 2021–September 18, 2026, with a price explorer, indexed peer comparisons, sectors, return/drawdown map, historical dip flags and retrospective 21-trading-day outcomes. These are historical prices, not live quotes or predictions. Market archive dates are distinct from filing dates. Methodology and corporate-action treatment are inherited, not independently revalidated for commercial use.
- **Research notebook:** a question, working hypothesis, supporting/contrary evidence, unknowns, next check and status, with revision history. The Python app stores notes in local SQLite and can link the original saved answer; the website stores notes only in the visitor's browser and supports JSON export. Neither version automatically verifies personal research notes.
- **Newer-report ingestion:** download a newer NVIDIA report from SEC or import its HTML/UTF-8 text together with NVIDIA submissions JSON. The app checks the company, accession metadata, form and report date, records hashes, and refuses to overwrite different text under an existing accession. Manual files are not independently authenticated against SEC.
- **Selected-report research:** imported reports use their own search-only agent context. The baseline calculation tool is not offered, avoiding accidental substitution of old numbers. Saved answers and exported briefs retain the selected report's date and accession. Importing a report does not recalculate the baseline financial charts.
- **Compare two filings:** inspect ranked excerpts for the same topic side by side and view candidate text differences. This is not full section alignment or verified disclosure-change detection: differences can arise from retrieval. No unsupported cross-period numerical growth is calculated.
- **Research briefs:** download the answer, applicable Python table, source quotations and limitations as a printable HTML file.

### Evidence-first answers

New research requests no longer accept free-form explanatory prose as the final answer. After retrieval, the model calls a structured selection tool with a small plan: allowed financial finding IDs, returned evidence source IDs, whole-passage indexes, and its assessment of whether the retrieved evidence supports, partially addresses, or cannot establish the requested conclusion. That assessment is a model judgment, not a software guarantee.

Python does not use invented finding IDs, unreturned source IDs, invalid passage indexes or model-written quotations. It calculates comparisons from F1, preserves exact end dates and units, copies whole retrieved passages directly, and appends the source's existing limitations. If the selection format cannot be used but sources were retrieved, a clearly labeled fallback assembles question-relevant available facts and passages without displaying the unvalidated prose. Missing sources or transport failures still produce no substantive answer. No automatic paid retry is made. Imported reports remain search-only.

This removes the model's opportunity to reverse a numerical comparison, turn a component growth rate into a different expense growth claim, or rewrite a quoted cash-flow offset as a quantified explanation of the growth-rate gap. It does **not** prove that the chosen quote is relevant or complete, validate the company's assertions independently, or establish an answer to an unsupported question. The AI can still choose an irrelevant passage, omit an important finding, or abstain unnecessarily. Those behaviors require live evaluation and human review.

The tradeoff is deliberate: answers contain calculated findings, exact disclosures and explicit limits instead of unrestricted model-written paraphrases. No extra reviewer-model request is added. The model can submit the final selection through tool calling. Initial live attempts were rejected for selection-format issues; their failed outputs and safe diagnosis are retained under `evaluation/evidence-first-initial-failures/`. A recoverable, labeled evidence fallback was subsequently added to avoid blocking useful retrieved material for formatting issues. The evaluation runner now stops after its first failure by default to avoid repeated paid failures. Older saved answers remain unchanged and are labeled as legacy free-form answers; the internal legacy path remains for reproducibility tests. New history and briefs preserve the evidence-first format and selection provenance.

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

## One project, two ways to use it

| | Full research app | Public demo |
| --- | --- | --- |
| Where | Runs on your computer at `http://127.0.0.1:8501/` | GitHub Pages website |
| Ask a new AI question | Yes: **Your research question** at the top, then **Research NVIDIA** | No: the AI answers are recorded examples |
| Filing keyword search and charts | Yes | Yes |
| Notebook storage | Local SQLite, linkable to saved answers | This browser's local storage; export a backup |
| Report import/comparison | Yes | No |
| API access | Uses your private local Parley configuration only when requested | No model requests or private key |

They share project code and historical data, but are separate interfaces. Notes and answers are not automatically synchronized between them. GitHub Pages does not run the Python backend. A single publicly hosted live AI app would require backend hosting and separate access/budget controls; it is not required by the provided class deliverables.

On a Mac with the Python environment already set up, double-click **Open Signal.command** in the project folder. It opens the existing app on port 8501, or starts it if needed. Keep its Terminal window open while the server is running.

## Public interactive demo

[Open Signal in your browser](https://yara-alsinan.github.io/signal/)

Hosted on GitHub Pages; no installation or API key is needed. The website includes historical financial charts, full-filing keyword search, a browser-local notebook, Stock Sense market context, and four actual saved AI answers. It is clearly labeled as a recorded demo of the historical snapshot: it makes no model calls and does not update answers or data. The full Python application below additionally supports new AI answers, persistent local history, a notebook linked to saved research, and newer-report import/comparison.

The static site is in `docs/`; GitHub Pages publishes `main` → `/docs`. Its `data.json` contains only public financial inputs and saved research outputs, without credentials, request headers or private configuration. Public visitors do not share a writable SQLite history; browser notes are local to each visitor and are not synchronized. Updating the Python app does not automatically regenerate these recorded demo assets.

## Final video (4:04)

[Watch the final video on YouTube](https://youtu.be/RV5y7SfSMo8) · [Video file](video/Signal-Final.mp4) · [Transcript](video/Signal-Final-Transcript.txt) · [English subtitles](video/Signal-Final.srt) · [Production credits](video/Signal-Final-Credits.txt)

The updated presentation follows a fictional researcher from a market headline through Stock Sense charts, reproducible NVIDIA financial comparisons, exact filing evidence, an honest unknown, a linked research notebook and the manual filing workspace. It combines actual local app screen recordings and saved user-run live answers with animated illustrations, motion graphics and Sarah narration generated with ElevenLabs. No new paid research requests were made while recording. The opening news image is illustrative.

The code demonstrated is the evidence-first pilot at commit `db158f8`. Financial inputs remain the historical August 26, 2026 filing; the separate market archive ends September 18, 2026. The video shows 62 automated tests and a repeated twelve-question development review: arithmetic improved from 8/10 to 10/10, and evidence support from 6/12 to 11/12. These are Codex-assisted development reviews, not independent held-out accuracy estimates. All twelve final answers used the labeled evidence fallback. Failures remain available in `evaluation/`; a remaining method-label issue was corrected after evaluation without claiming a higher score. Automated SEC access remained blocked, and newer-filing ingestion was tested with labeled synthetic fixtures.

The final seven-second introduction overlay defines Signal clearly while preserving the original narration and 4:04 runtime. The earlier screenshot-based final video remains in Git history; the midpoint video below remains available as an archive.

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
- A bounded AI tool loop: the model selects read-only financial/evidence tools and a structured evidence plan; Python renders new answers.
- A separate facts table, evidence-first answer, and expandable source evidence; earlier free-form answers retain their original wording.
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

If an update changes a helper function and an already-running app still shows an old import/signature error, stop its Terminal server with **Ctrl+C**, then start it again. This clears imported Python modules without deleting saved history. A browser refresh alone may not reload an imported module.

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
         Validated selection → Python facts + exact quotes + source limits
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
| `filing_search.py` | Full-report lexical retrieval with exact source offsets and hashes |
| `filing_workspace.py` | Validate/import NVIDIA reports and compare candidate excerpts |
| `research_notebook.py` | Link questions to saved evidence and preserve note revisions |
| `market_ui.py` / `market_context.py` | Stock Sense charts and market-to-research handoff |
| `financial_history.py` | Select comparable annual observations with per-point provenance |
| `research_brief.py` | Export answers, calculations and source evidence |
| `answer_checks.py` | Flag narrow known error patterns, including legacy free-form answers |
| `evidence_answer.py` | Validate the AI selection plan and render bounded facts/exact quotations |
| `data/` | Public historical input snapshots |
| `evidence/` | Curated passage with provenance and validation metadata |

This uses an existing language model; no custom LLM is trained. For the baseline report, the model can select four read-only tools: financial comparison, cash-flow evidence, topic-specific profitability/EPS evidence, and full-filing keyword search. Imported reports offer only search over their own text. The agent does not browse the open web. A returned citation ID confirms retrieval, not the truth of every claim in the answer.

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

### Expanded twelve-task run · December 3, 2026

All twelve tasks returned an answer. Under a conservative full-answer review, numerical correctness passed 8/10 applicable tasks, period/source selection 9/11, and evidence support and interpretation each 6/12. A correct main answer does not excuse an incorrect extra claim. These are Codex-assisted development judgments, not independent certification. Raw outputs, per-question reasons, implementation hashes and separate scores are preserved in [the expanded run](evaluation/full-workspace-12/review.json).

The supported management explanation (Q09) and deliberately unanswerable causal-amount question (Q10) both passed. Failures included a reversed numerical comparison, attaching a 120% compute-infrastructure rate to total R&D, invented fiscal labels, and unsupported attribution of observed growth-rate gaps. This run must not be presented as the earlier 90% evidence score or as proof of production reliability.

After this run, narrow regression checks were added to the app and exported briefs to flag three observed patterns: reversed percentage comparisons, the specific R&D rate error, and the incorrect baseline fiscal labels. They preserve the original answer and warn that review is needed. No warning does **not** mean an answer is verified; causal overstatement and other unrecognized errors still require review. The original live quality scores are unchanged. The subsequent evidence-first format was evaluated separately, as described below; none of the earlier percentages certify the new format.

### Evidence-first recovery evaluation

The subsequent Q01 smoke test and eleven-task batch used identical implementation hashes. All twelve returned answers through the labeled retrieved-evidence fallback. The structured selection path was **not** demonstrated successfully by the live model. Python assembled relevant available facts and whole retrieved passages instead of showing unvalidated model prose.

Under the same conservative development rubric, numerical correctness was 10/10 applicable (previously 8/10), period/source selection 11/11 (previously 9/11), evidence support 11/12 (previously 6/12), and interpretation 11/12 (previously 6/12). A Q10 method-label mistake remains scored as a failure: the fallback incorrectly described its software-generated assessment as AI-generated. The wording was corrected after capture; no live rerun or upgraded score is claimed for that label correction.

See [the recovery review](evaluation/evidence-first-recovery/review.json) for raw answers, per-task reasons, code hashes and remaining limits. This is a change to the product's answer assembly and presentation, **not** evidence that free-form model reasoning improved. These are repeated development questions, reviewed with Codex assistance, not independent certification or held-out accuracy. Simple fallback question matching may miss intent; relevance and completeness still need human review. Q05/Q06 retrieved figures without topic evidence, so their answers explicitly limit interpretation rather than inventing management explanations.

### Repeat the twelve live reference tasks

Run this yourself with your private local configuration. It can use up to 48 model requests and Parley credits:

```sh
python evaluate.py --ids Q01 Q02 Q03 Q04 Q05 Q06 Q07 Q08 Q09 Q10 Q11 Q12 --live
```

Omit `--live` to preview questions without loading credentials. Outputs go to `evaluation-runs/<UTC-run>/`; failures, safe failure categories and implementation hashes are retained. By default the runner stops after the first failed question; `--keep-going` explicitly allows continuing. Scores start unreviewed. Review each answer against [evaluation.md](evaluation.md), including the actual returned evidence, before publishing any new score. Do not substitute mocked interface tests for live answer-quality evaluation.

## Limitations and next steps

- AI filing research supports NVIDIA only. The validated calculation dashboard covers one historical filing and two six-month periods; the annual history is separate. Imported filings provide text research and comparison, not recalculated financial charts.
- Curated cash-flow, profitability and EPS excerpts. Gross-margin drivers do not fully decompose operating-margin changes, and reported repurchases do not reconcile the full weighted-average diluted share change.
- Whole-passage selection prevents invented paraphrases in new answers. Source/selection checks do not establish semantic relevance, completeness or the truth of a company disclosure. Legacy free-form answers may still contain invented explanations.
- Stock prices are historical archives, not live quotes. There is no valuation model, automatic financial-chart update or scheduled SEC ingestion. Saved answers and notes remain tied to their original report.
- No buy/sell recommendations. Signal supports investigation; its usefulness and repeat use remain to be tested.

The 12-question baseline and matched ten-question rerun have been reviewed with Codex assistance; successes and failures are preserved in `evaluation/`. See `evaluation/baseline/review.json` and `evaluation/revision-1/review.json`. On the matched subset, numeric scores improved from 7/8 to 8/8, period/source scores from 7/9 to 9/9, and evidence/interpretation scores from 1/10 to 9/10. These are single-run development reviews, not independent human certification or held-out accuracy. Q07 remains flagged for overstatement; Q04/Q05 were not rerun. Full-filing retrieval and a manual newer-report workspace have since been added; they are outside those earlier scores. The expanded twelve-task run is retained and reviewed separately under `evaluation/full-workspace-12/`. Review of a real imported newer filing and independent user evaluation remain to be completed.

## AI assistance

Developed interactively with Codex assistance for implementation, debugging, documentation and test design. Runtime explanations use Claude through MIT Parley. Yara selected the scope and reviewed live outputs; the repository documents remaining limitations rather than claiming full verification.

## Verification of the connected local workflow

A headless integration check exercises market observation → prepared question → mocked research → saved answer and sources → linked notebook note → reopen in a fresh app session. The model call is simulated, credentials are explicitly blocked, and a temporary SQLite database is used. This establishes workflow mechanics, not live answer quality. The twelve-task run above separately assesses live outputs.
