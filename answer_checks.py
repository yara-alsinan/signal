"""Narrow regression warnings, not a semantic verifier or an answer rewriter."""
import re


def review_warnings(answer, sources):
    text = re.sub(r'[*_`]', '', answer)
    warnings = []
    comparison = r'(\d+(?:\.\d+)?)\s*%\s*,?\s*(?:which\s+)?(?:exceeds|is higher than|is greater than)\s+(?:the\s+)?(\d+(?:\.\d+)?)\s*%'
    for match in re.finditer(comparison, text, re.IGNORECASE):
        first, second = map(float, match.groups())
        if first <= second:
            warnings.append('Contradictory percentage comparison: %g%% does not exceed %g%%. Check the Python facts before using this answer.' % (first, second))
    e2 = sources.get('E2', {})
    if '120% increase in compute infrastructure' in e2.get('quote', ''):
        if re.search(r'(?:R&D|research and development) expenses\s+(?:grew|increased|rose)\s+(?:by\s+)?120\s*%', text, re.IGNORECASE):
            warnings.append('The retrieved 120% rate applies to compute infrastructure, not total R&D expenses. The AI has attached the rate to the wrong measure.')
    f1 = sources.get('F1', {})
    if tuple(f1.get('periods', {}).get('current', ())) == ('2026-01-26', '2026-07-26'):
        if re.search(r'\b(?:Q3|H1)\s+(?:of\s+)?fiscal\s+2026\b', text, re.IGNORECASE):
            warnings.append('The AI added an incorrect fiscal-period label for this comparison. Use the tool’s exact six-month end dates; the current period is in NVIDIA fiscal 2027.')
    return list(dict.fromkeys(warnings))
