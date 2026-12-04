"""Portable, print-ready research brief. Only explicit research fields are exported."""
from datetime import datetime, timezone
from html import escape
from urllib.parse import urlparse
from fact_display import comparison_rows
from answer_checks import review_warnings


def brief_html(question, result, saved_at=None):
    e = lambda value: escape(str(value), quote=True)
    answer = result.get('answer')
    sources = result.get('sources')
    if not isinstance(answer, str) or not isinstance(sources, dict) or not sources:
        raise ValueError('A completed sourced answer is required.')
    source_sections = []
    for source_id, source in sources.items():
        url = source.get('source_url', '')
        parsed = urlparse(url)
        link = ('<a href="%s">Open SEC source</a>' % e(url)) if parsed.scheme == 'https' and parsed.hostname == 'www.sec.gov' else ''
        quote = '<blockquote>%s</blockquote>' % e(source['quote']) if source.get('quote') else ''
        locator = source.get('locator', {})
        provenance = ''
        if locator:
            provenance = '<p class="small">Text offsets %s–%s · SHA-256: %s</p>' % (e(locator.get('start')), e(locator.get('end')), e(source.get('source_sha256', '')))
        source_sections.append('<section><h3>[%s] %s</h3>%s%s%s<p class="small">%s</p></section>' %
                               (e(source_id), e(source.get('section', 'Financial comparison')), link, quote, provenance, e(source.get('limitation', ''))))
    facts = ''
    if 'F1' in sources:
        rows = comparison_rows(sources['F1']); columns = list(rows[0])
        facts = '<h2>Python-calculated facts</h2><table><thead><tr>'+''.join('<th>%s</th>' % e(c) for c in columns)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>%s</td>' % e(row[c]) for c in columns)+'</tr>' for row in rows)+'</tbody></table>'
    if 'F1' in sources:
        shares = sources['F1']['metrics']['Diluted weighted-average shares']
        change = (shares['current'] - shares['prior']) / 1e6
        facts += '<p class="small">Weighted-average diluted share change: %+.0f million shares. EPS uses reported rounded values.</p>' % change
    context = result.get('filing_context', {'filed':'2026-08-26'})
    exported = datetime.now(timezone.utc).isoformat()
    flags = ''.join('<p><strong>Needs review:</strong> %s</p>' % e(w) for w in review_warnings(answer, sources))
    if result.get('answer_format') == 'evidence_first_v1':
        method = 'A retrieved-evidence fallback was used because the AI selection format could not be used.' if result.get('selection_method') == 'fallback_from_retrieved_tools' else 'The AI selected finding IDs and whole passages.'
        flags += '<p class="small">Evidence-first format: %s Python rendered the numbers, copied quotations and source limits. Selection relevance and completeness still require review.</p>' % method
    return '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Signal research brief</title>
<style>body{font:16px/1.65 system-ui,sans-serif;color:#17253c;max-width:960px;margin:45px auto;padding:0 24px}h1{color:#236b61}h2{margin-top:32px}section{border-top:1px solid #ddd;padding:16px 0}blockquote{white-space:pre-wrap;border-left:3px solid #236b61;margin-left:0;padding-left:18px}.answer{white-space:pre-wrap}.small{font-size:12px;color:#52617a;overflow-wrap:anywhere}table{border-collapse:collapse;width:100%%;font-size:13px}td,th{padding:9px;border-bottom:1px solid #ddd;text-align:left}@media print{body{margin:15px}section{break-inside:avoid}}</style>
<h1>Signal · Research brief</h1><p><strong>Question:</strong> %s</p><p class="small">NVIDIA research filing · %s · Saved answer: %s · Exported: %s</p>
<p class="small">AI interpretation requires review. Exporting does not verify an answer or update its data. This brief preserves the original answer, including its Markdown notation.</p>%s%s<h2>AI answer</h2><div class="answer">%s</div><h2>Source evidence</h2>%s</html>''' % (e(question),e(context['filed']),e(saved_at or 'not saved'),e(exported),facts,flags,e(answer),''.join(source_sections))
