"""Signal's local web interface. Credentials load only on Research clicks."""

import streamlit as st
import sqlite3
from history import save_research, list_research, load_research
from history import save_filing_check, latest_filing_check
from filing_check import check_filings, parse_metadata_file
from urllib.error import URLError, HTTPError

from agent import run_research, DEFAULT_QUESTION
from parley_client import ParleyClient, ParleyError
from research_tools import get_financial_comparison
from fact_display import comparison_rows
from filing_search import search_filing
from research_brief import brief_html
from dashboard_data import chart_data
from filing_workspace import list_reports, load_report
from workspace_ui import render_annual_history, render_notebook, render_filing_workspace
from compare_nvidia import ACCESSION
from market_ui import render_market_context
from answer_checks import review_warnings

st.set_page_config(page_title="Signal | Full research app", page_icon="◈", layout="wide")
st.markdown("""<style>
.stApp {background:#f5f7fb;color:#17253c;}
.block-container {max-width:1160px;padding-top:2.5rem;}
[data-testid="stMetric"] {background:white;border:1px solid #e2e8f0;border-radius:16px;padding:20px;}
[data-testid="stMetricLabel"] {color:#52617a;}
.eyebrow {color:#26756c;font-size:12px;font-weight:700;letter-spacing:2px;}
.hero {font-size:46px;font-weight:750;letter-spacing:-2px;margin-bottom:0;}
.subtitle {color:#52617a;font-size:18px;margin-bottom:28px;}
</style>""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## ◈ Signal")
    st.caption("The agentic research arm of Stock Sense")
    st.divider()
    st.markdown("**Company**\n\nNVIDIA · NVDA")
    st.markdown("**Dashboard coverage**\n\nSix months ended July 26, 2026 versus July 27, 2025")
    st.caption("Dashboard baseline · August 26, 2026. Imported filings can be selected for research; the dashboard does not update automatically.")
    st.divider()
    st.markdown("**How research works**\n\n1. Choose a question\n2. The agent selects tools\n3. Inspect and export the answer and evidence")
    st.caption("AI: Claude Haiku 4.5 via MIT Parley. Each Research click uses API credits. No requests occur just from opening this page.")

st.markdown('<div class="eyebrow">COMPANY RESEARCH, WITH EVIDENCE</div>', unsafe_allow_html=True)
st.markdown('<div class="hero">Follow the changes.</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Connect market context, filing evidence, and the research questions worth revisiting.</div>', unsafe_allow_html=True)

st.info("Full research app · running on your Mac. Type a new question below to generate an AI answer using your Parley access. The data comes from the selected saved filing; it is not an automatic live-data feed.")

try:
    figures = get_financial_comparison()
except (ValueError, KeyError, OSError, TypeError):
    st.error("The local financial snapshot could not be validated. Check the project data files.")
    st.stop()

if "pending_workspace_tab" in st.session_state:
    st.session_state["workspace_tabs"] = st.session_state.pop("pending_workspace_tab")
if "pending_market_note" in st.session_state:
    draft = st.session_state.pop("pending_market_note")
    st.session_state["notebook_choice"] = 0
    for field, value in draft.items():
        st.session_state["note_0_" + field] = value
research_tab, market_tab = st.tabs(["Research & evidence", "Stock Sense"], key="workspace_tabs")

with research_tab:
    reports = list_reports()
    report_labels = {r["accession"]: "%s · filed %s · report period %s" % (r["form"],r["filed"],r["report_date"]) for r in reports}
    st.markdown("### Ask Signal a question")
    questions = {
        "Cash flow versus revenue": DEFAULT_QUESTION,
        "Operating profitability": "Did operating profitability improve? Compare operating income growth and operating margins for the supported six-month periods. State what the evidence cannot explain.",
        "Earnings per share": "How did diluted GAAP earnings per share change? Compare EPS growth, net income growth and weighted-average diluted shares for the supported six-month periods. Note rounded EPS and limits on causal attribution.",
        "Management's cash-flow explanation": "What explanation does management give for the operating cash-flow increase?",
        "What the evidence cannot quantify": "Exactly how much of the revenue versus operating cash-flow growth-rate gap did longer payment terms cause?",
    }
    if "pending_research_question" in st.session_state:
        st.session_state["custom_question"] = st.session_state.pop("pending_research_question")
        st.success("A market-context question is ready. Review it, then click Research NVIDIA to request an AI answer.")
    with st.form("research"):
        custom_question = st.text_area("Your research question", key="custom_question", max_chars=1200,
                                       placeholder="What does NVIDIA disclose about customer concentration, and what remains uncertain?",
                                       help="A typed question takes priority over the suggested question. Research NVIDIA makes new model requests and uses Parley credits.")
        st.caption("Type any question within this filing's coverage, or leave the box blank to use the suggested question below.")
        submitted = st.form_submit_button("Research NVIDIA", type="primary", key="run_research")
        with st.expander("Suggested questions and selected filing"):
            selected = st.selectbox("Research focus", list(questions))
            st.write(questions[selected])
            selected_report = st.selectbox("Filing to research", list(report_labels), index=list(report_labels).index(ACCESSION),
                                           format_func=lambda value:report_labels[value], key="research_filing")
            st.caption("The dashboard remains the validated baseline. Imported reports change the evidence workspace, not the baseline charts.")

    if submitted and custom_question and len(custom_question.strip()) < 3:
        st.error("Please enter a question of at least three characters.")
        submitted = False
    if submitted:
        active_question = custom_question.strip() if custom_question and custom_question.strip() else questions[selected]
        st.session_state.pop("research_result", None)
        st.session_state.pop("research_question", None)
        with st.status("Researching the filing…", expanded=True) as status:
            try:
                labels = {"get_financial_comparison": "Checking financial figures and calculated changes",
                          "get_cash_flow_evidence": "Retrieving the curated management passage"}
                labels["get_topic_evidence"] = "Retrieving topic-specific filing excerpts"
                labels["search_filing"] = "Searching the full saved filing for relevant passages"
                labels["submit_evidence_selection"] = "Validating selected findings and copying exact evidence"
                workspace = load_report(selected_report) if selected_report != ACCESSION else None
                result = run_research(active_question, ParleyClient(),
                                      lambda name: st.write(labels.get(name, "Unsupported tool requested")), workspace=workspace)
            except (ParleyError, ValueError, OSError):
                status.update(label="Research could not be completed", state="error")
                st.error("No validated answer was returned. Access, response format or evidence-selection validation may have failed. Earlier saved research is preserved. No automatic retry was made; incomplete requests may still use credits. Credentials and raw errors are hidden.")
            else:
                st.session_state["research_result"] = result
                st.session_state["research_question"] = active_question
                st.session_state.pop("history_metadata", None)
                st.session_state.pop("research_saved_at", None)
                try:
                    record_id = save_research(active_question, result)
                    st.session_state["saved_record_id"] = record_id
                    st.session_state["research_saved_at"] = load_research(record_id)["created_at"]
                except (sqlite3.Error, ValueError, OSError):
                    st.warning("The answer is available below, but could not be saved to local history.")
                status.update(label="Research ready · inspect the evidence below", state="complete", expanded=False)

    st.subheader("Saved research")
    st.caption("Stored locally in SQLite. Reopening an answer makes no AI request. Saved answers remain unreviewed unless independently checked.")
    try:
        records = list_research()
        if records:
            labels = {r["id"]: "%s UTC · %s" % (r["created_at"][:19].replace("T", " "), r["question"]) for r in records}
            chosen = st.selectbox("Choose a saved answer", list(labels), format_func=lambda value: labels[value], key="history_choice")
            if st.button("Open saved answer", key="open_history"):
                record = load_research(chosen)
                st.session_state["research_result"] = record["result"]
                st.session_state["research_question"] = record["question"]
                st.session_state["history_metadata"] = record
        else:
            st.info("No saved research yet. Complete a research request to save its answer and sources.")
    except (sqlite3.Error, ValueError, OSError):
        st.warning("Local history is unavailable. Existing research display is unaffected.")

    if "research_result" in st.session_state:
        result = st.session_state["research_result"]
        st.divider()
        st.caption("ANSWER TO: " + st.session_state["research_question"])
        if st.session_state.get("history_metadata"):
            saved = st.session_state["history_metadata"]
            st.caption("Reopened from local history · saved %s · review status: %s" % (saved["created_at"], saved["review_status"]))
        context = result.get("filing_context", {"filed":"2026-08-26","accession":ACCESSION})
        st.caption("Research filing: %s · accession %s. Saved answers do not update automatically." % (context["filed"],context["accession"]))
        financial_source = result["sources"].get("F1")
        if financial_source:
            with st.container(border=True):
                st.subheader("Python-calculated facts")
                st.caption("Formatted from the calculation tool, independently of the AI explanation.")
                st.table(comparison_rows(financial_source), alt="NVIDIA financial comparison calculated in Python")
                shares = financial_source["metrics"]["Diluted weighted-average shares"]
                share_change_millions = (shares["current"] - shares["prior"]) / 1e6
                st.caption("Weighted-average diluted share change: %+.0f million shares. EPS growth uses reported rounded EPS." % share_change_millions)
                st.markdown("[F1 · Open SEC filing](%s)" % financial_source["source_url"])
        evidence_first = result.get("answer_format") == "evidence_first_v1"
        st.subheader("Evidence-first answer" if evidence_first else "AI interpretation and evidence limits")
        if evidence_first and result.get("selection_method") == "fallback_from_retrieved_tools":
            st.caption("Retrieved-evidence fallback: Python assembled relevant available facts and whole passages because the model's selection format could not be used. Review relevance and completeness.")
        else:
            st.caption("Claude selected the findings and whole passages. Python supplies the financial wording, exact quotes and source limits. Review selection relevance and completeness." if evidence_first else "Legacy free-form answer: generated by Claude before evidence-first selection was enabled. It may contain unsupported claims; check the evidence below.")
        for warning in review_warnings(result["answer"], result["sources"]):
            st.warning(warning, title="Needs review · a known error pattern was detected")
        st.markdown(result["answer"])
        st.markdown("### Inspect the sources")
        for source_id, source in result["sources"].items():
            with st.expander("[%s] %s" % (source_id, "Financial figures and calculations" if source_id == "F1" else source.get("section", "Management explanation"))):
                st.markdown("[Open SEC filing](%s)" % source["source_url"])
                if source.get("quote"):
                    st.write(source["quote"])
                    st.caption(source["retrieval_method"])
                else:
                    st.json({"periods": source["periods"], "metrics": source["metrics"],
                             "operating_margin_percent": source["operating_margin_percent"]})
                st.caption(source["limitation"])
        st.caption(("%d model requests · %d tokens reported · Findings and passage selections validated; relevance and completeness still require review." if evidence_first else "%d model requests · %d tokens reported · Source IDs checked; claim accuracy still requires review.") % (result["model_requests"], result["total_tokens"]))
        saved_at = st.session_state.get("history_metadata", {}).get("created_at") or st.session_state.get("research_saved_at")
        st.download_button("Download research brief", brief_html(st.session_state["research_question"], result, saved_at),
                           file_name="Signal-NVIDIA-Research-Brief.html", mime="text/html", key="download_brief", on_click="ignore",
                           help="Includes the original answer, calculation table when retrieved, source quotations and limits. Open the HTML in a browser and print to PDF if needed.")

    st.divider()
    st.subheader("Explore the financial and market context")
    metrics = figures["metrics"]
    cols = st.columns(3)
    cols[0].metric("Revenue · six months", "$%.1fB" % (metrics["Revenue"]["current"] / 1e9),
                   "%.1f%% year over year" % metrics["Revenue"]["growth_percent"], delta_color="off")
    cols[1].metric("Operating cash flow · six months", "$%.1fB" % (metrics["Operating cash flow"]["current"] / 1e9),
                   "%.1f%% year over year" % metrics["Operating cash flow"]["growth_percent"], delta_color="off")
    cols[2].metric("Operating margin", "%.1f%%" % figures["operating_margin_percent"]["current"],
                   "%+.1f percentage points" % figures["operating_margin_change_percentage_points"], delta_color="off")
    st.caption("Calculated in Python from the saved SEC company-facts snapshot. Percentage changes use unrounded figures.")

    extra = st.columns(3)
    extra[0].metric("Net income · six months", "$%.1fB" % (metrics["Net income"]["current"] / 1e9),
                    "%+.1f%% year over year" % metrics["Net income"]["growth_percent"], delta_color="off")
    extra[1].metric("Diluted GAAP EPS", "$%.2f" % metrics["Diluted EPS"]["current"],
                    "%+.1f%% · rounded reported EPS" % metrics["Diluted EPS"]["growth_percent"], delta_color="off")
    extra[2].metric("Weighted-average diluted shares", "%.3fB" % (metrics["Diluted weighted-average shares"]["current"] / 1e9),
                    "%+.0f million shares" % ((metrics["Diluted weighted-average shares"]["current"] - metrics["Diluted weighted-average shares"]["prior"]) / 1e6), delta_color="off")
    visuals = chart_data(figures)
    st.subheader("Financial picture")
    st.caption("Two comparable six-month observations, not a stock-price or quarterly time series. Hover over charts to inspect values.")
    business_tab, margin_tab, eps_tab = st.tabs(["Business growth", "Profitability and cash", "Per-share performance"])
    with business_tab:
        left, right = st.columns(2)
        with left:
            st.markdown("**Sales and cash generation**")
            st.bar_chart(visuals["business"], x="Period", y=["Revenue ($B)", "Operating cash flow ($B)"], stack=False,
                         y_label="USD billions", height=300, alt="Revenue and operating cash flow in the two supported six-month periods")
        with right:
            st.markdown("**Year-over-year growth**")
            st.bar_chart(visuals["growth"], x="Measure", y="Growth (%)", horizontal=True, height=300,
                         alt="Year-over-year growth of revenue, operating cash flow, income and reported diluted EPS")
    with margin_tab:
        left, right = st.columns(2)
        with left:
            st.markdown("**Operating margin**")
            st.bar_chart(visuals["profitability"], x="Period", y="Operating margin (%)", y_label="Percent", height=300,
                         alt="Operating margin increased between the supported six-month periods")
        with right:
            st.markdown("**Operating cash flow / revenue**")
            st.bar_chart(visuals["profitability"], x="Period", y="Cash flow / revenue (%)", y_label="Percent", height=300,
                         alt="Operating cash flow as a percentage of revenue for each six-month period")
            st.caption("A descriptive ratio, not a score of earnings quality or a causal explanation. Timing and working capital can affect it.")
    with eps_tab:
        left, right = st.columns(2)
        with left:
            st.markdown("**Diluted GAAP EPS**")
            st.bar_chart(visuals["per_share"], x="Period", y="Diluted EPS ($/share)", y_label="USD per share", height=300,
                         alt="Reported rounded diluted EPS for the two six-month periods")
        with right:
            st.markdown("**Weighted-average diluted shares**")
            st.bar_chart(visuals["per_share"], x="Period", y="Weighted-average diluted shares (B)", y_label="Billions of shares", height=300,
                         alt="Weighted-average diluted shares decreased by 233 million year over year")
        st.caption("Rounded reported EPS and changing weighted-average shares do not establish a complete EPS-growth reconciliation.")
    with st.container(border=True):
        st.markdown("**Change monitor · descriptive signals to investigate**")
        st.write("Revenue growth exceeded cash-flow growth by %.1f percentage points. Operating margin changed %+.1f points. Cash flow / revenue changed %+.1f points." %
                 (visuals["cash_gap_pp"], figures["operating_margin_change_percentage_points"], visuals["cash_conversion_change_pp"]))
        st.caption("These are calculated observations. Evidence is needed to explain them; they are not investment recommendations.")

    render_annual_history()

    st.divider()
    st.subheader("Evidence explorer")
    st.caption("Search across the full saved filing without using AI credits. Candidate passages are ranked by word relevance, not confidence. Search does not update the filing.")
    with st.form("filing_search"):
        evidence_filing = st.selectbox("Evidence filing", list(report_labels), index=list(report_labels).index(ACCESSION),
                                       format_func=lambda value:report_labels[value], key="evidence_filing")
        query = st.text_input("Search the filing", key="filing_query", max_chars=400,
                              placeholder="Customer concentration, export restrictions, supply commitments…")
        searched = st.form_submit_button("Search filing evidence", key="search_evidence")
    if searched:
        try:
            st.session_state["evidence_search"] = search_filing(query, document=load_report(evidence_filing) if evidence_filing != ACCESSION else None)
        except (ValueError, OSError, KeyError, TypeError):
            st.session_state.pop("evidence_search", None)
            st.error("Enter a topic of 3–400 characters. The saved filing must match its validated source hash.")
    if st.session_state.get("evidence_search"):
        search = st.session_state["evidence_search"]
        st.caption("Searched %s characters · filed %s · query: %s" % (format(search["searched_characters"], ","),search["filed"],search["query"]))
        if not search["matches"]:
            st.info("No matching passages for this query. Try different topic words; this does not establish that the filing lacks relevant information.")
        for rank, passage in enumerate(search["matches"], 1):
            with st.expander("Match %d · [%s]" % (rank, passage["source_id"]), expanded=rank == 1):
                st.write(passage["quote"])
                st.markdown("[Open SEC filing](%s)" % passage["source_url"])
                st.caption("Exact text location: %d–%d · matched words: %s" % (passage["locator"]["start"], passage["locator"]["end"], ", ".join(passage["matched_terms"])))
                st.caption(passage["limitation"])


    st.divider()
    st.subheader("Check for newer filings")
    st.caption("Refresh SEC filing metadata manually. This uses no AI credits and preserves existing answers. Calculations stay pinned to the evaluated August 26, 2026 filing.")
    st.markdown("[View NVIDIA filings directly on SEC](https://www.sec.gov/edgar/browse/?CIK=1045810&owner=exclude)")
    with st.expander("Import SEC metadata if automated access is blocked"):
        st.markdown("[Open SEC submissions JSON](https://data.sec.gov/submissions/CIK0001045810.json). Save that JSON file from your browser, then select it below. Imported data is labeled as a snapshot; its download time and authenticity are not independently verified.")
        uploaded = st.file_uploader("SEC submissions JSON file", type=["json"], key="metadata_upload")
        if st.button("Import filing metadata", key="import_metadata", disabled=uploaded is None):
            try:
                if uploaded is None:
                    raise ValueError("Choose a metadata file first.")
                save_filing_check(parse_metadata_file(uploaded.getvalue()))
                st.success("Imported metadata saved. Research calculations and earlier answers are unchanged.")
            except (ValueError, KeyError, TypeError, OSError, sqlite3.Error):
                st.error("Invalid or unsavable metadata. Expected NVIDIA SEC submissions JSON under 4 MB. Earlier records are preserved.")
    if st.button("Check SEC filings", key="check_filings"):
        with st.spinner("Checking recent SEC filings…"):
            try:
                save_filing_check(check_filings())
                st.success("Filing metadata checked and saved locally.")
            except HTTPError as error:
                st.error("SEC returned HTTP %s. The automated check is unavailable; use the SEC link above. Earlier checks and research are preserved, and the analysis has not refreshed." % error.code)
            except (URLError, OSError, ValueError, KeyError, TypeError, sqlite3.Error):
                st.error("The check could not be completed or saved. The last successful check and research are preserved. Try again later; there is no automatic retry.")
    try:
        check = latest_filing_check()
        if check:
            latest = check["latest_recent_report"]
            st.caption("Last saved metadata check/import: " + check["checked_at"])
            st.caption("Metadata origin: " + check.get("origin", "legacy check") + "; time shown is check/import time, not the filing publication time.")
            st.markdown("Latest annual/quarterly report in the returned recent filings: **%s · filed %s · report period %s**" % (latest["form"], latest["filing_date"], latest["report_date"]))
            st.markdown("[Open filing directory](%s)" % latest["url"])
            if check["newer_or_same_day_other_filings"]:
                st.warning("Other filings dated on or after the research snapshot were found. They have not been analyzed or activated. Research remains historical.")
            else:
                st.info("No other annual/quarterly filing dated on or after the research snapshot was found in this response. This does not validate all reported financial facts.")
        else:
            st.caption("No SEC metadata check saved yet.")
    except (sqlite3.Error, OSError, ValueError, KeyError, TypeError):
        st.warning("Saved filing-check details are unavailable.")

    with st.expander("Understand the measures and current coverage"):
        st.write(figures["learning_note"])
        st.write("This prototype covers one company and two six-month periods. Evidence tools retrieve curated excerpts and search the full saved filing using lexical ranking. Retrieved excerpts do not establish complete causal decompositions, and relevant passages may be missed. A separate historical Stock Sense market archive is available. Imported reports can be researched, but baseline financial charts do not automatically refresh. No buy/sell recommendations are included. Research is saved locally in SQLite with its original sources; it is not automatically updated or marked verified.")
        st.markdown("[Financial source: NVIDIA SEC filing](%s)" % figures["source_url"])

    render_notebook()
    render_filing_workspace()

with market_tab:
    render_market_context(show_archive=True)
