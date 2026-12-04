"""Deterministic lexical retrieval over the complete saved filing, with exact locators.

No embeddings, model calls or credentials. Ranking finds candidate passages; it does
not judge whether the passage supports a claim or prove the filing lacks information.
"""
from collections import Counter
from functools import lru_cache
from typing import Any
import hashlib
import json
import math
import re
from extract_evidence import SOURCE, SOURCE_URL, OUTPUT as EVIDENCE_FILE
from compare_nvidia import ACCESSION

STOP = frozenset('a an and are as at be been being by can did do does for from had has have how i in into is it its me of on or our that the their them these they this those to us was were what when where which who why will with would you your about explain tell say says'.split())
ALIASES = {'customers':'customer', 'suppliers':'supplier', 'risks':'risk', 'revenues':'revenue',
           'commitments':'commitment', 'payments':'payment', 'shares':'share', 'repurchases':'repurchase',
           'restrictions':'restriction', 'exports':'export', 'inventories':'inventory',
           'expenses':'expense', 'sales':'sale', 'concentrations':'concentration'}


def tokens(text):
    return [ALIASES.get(t, t) for t in re.findall(r'[a-z][a-z0-9-]*', text.lower()) if t not in STOP]


@lru_cache(maxsize=2)
def index_text(text):
    chunks = []
    start = 0
    while start < len(text):
        end = min(len(text), start + 1100)
        if end < len(text):
            boundary = text.rfind(' ', start + 650, end)
            if boundary > start:
                end = boundary
        left, right = start, end
        if left and not text[left-1].isspace():
            while left < right and not text[left].isspace(): left += 1
        while left < right and text[left].isspace(): left += 1
        while right > left and text[right - 1].isspace(): right -= 1
        passage = text[left:right]
        counts = Counter(tokens(passage))
        if counts:
            chunks.append((left, right, counts, sum(counts.values())))
        if end == len(text): break
        start = max(start + 1, end - 180)
    frequencies = Counter()
    for _, _, counts, _ in chunks:
        frequencies.update(counts.keys())
    average_length = sum(row[3] for row in chunks) / max(1, len(chunks))
    return chunks, frequencies, average_length


def search_filing(query, limit=3, *, document=None) -> dict[str, Any]:
    if not isinstance(query, str) or not 3 <= len(query.strip()) <= 400:
        raise ValueError('Use a search query between 3 and 400 characters.')
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 4:
        raise ValueError('Retrieve between one and four passages.')
    terms = set(tokens(query))
    if not terms:
        raise ValueError('Include a topic to search for.')
    raw = document['text'].encode('utf-8') if document is not None else SOURCE.read_bytes()
    text = raw.decode('utf-8')
    digest = hashlib.sha256(raw).hexdigest()
    if document is None and digest != json.loads(EVIDENCE_FILE.read_text())['source_sha256']:
        raise ValueError('Filing changed; validate the snapshot before searching it.')
    if document is not None and document.get('source_sha256', digest) != digest:
        raise ValueError('Selected report integrity check failed.')
    accession = document['accession'] if document else ACCESSION
    filed = document['filed'] if document else '2026-08-26'
    url = document['source_url'] if document else SOURCE_URL
    chunks, frequencies, average = index_text(text)
    ranked = []
    for start, end, counts, length in chunks:
        matched = terms.intersection(counts)
        if not matched: continue
        score = sum(math.log(1 + (len(chunks) - frequencies[t] + .5) / (frequencies[t] + .5)) *
                    counts[t] * 2.2 / (counts[t] + 1.2 * (.25 + .75 * length / average)) for t in matched)
        ranked.append((score, start, end, sorted(matched)))
    ranked.sort(key=lambda row: (-row[0], row[1]))
    matches: list[dict[str, Any]] = []
    for score, start, end, matched in ranked:
        # Avoid sending near-duplicate overlapping windows to the model.
        if any(max(0, min(end, m['locator']['end']) - max(start, m['locator']['start'])) > .4 * min(end-start, m['locator']['end']-m['locator']['start']) for m in matches):
            continue
        record = {'source_id': ('S%d' % start) if accession == ACCESSION else ('S%d%08d' % (int(digest[:8], 16), start)), 'source_url': url,
                  'accession': accession, 'filed': filed,
                  'section': 'Full-filing search · text characters %d–%d' % (start, end),
                  'quote': text[start:end], 'source_sha256': digest,
                  'locator': {'start': start, 'end': end},
                  'retrieval_method': 'BM25 lexical ranking over the full saved filing; exact text offsets and SHA-256 recorded. No model call.',
                  'matched_terms': matched, 'rank_score': round(score, 4),
                  'limitation': 'A retrieved passage is a candidate source, not verified support for every claim. Lexical ranking can miss relevant passages. Search covers the historical saved report only; a failed search is not proof of absence.'}
        matches.append(record)
        if len(matches) == limit: break
    result = {'query': query.strip(), 'matches': matches, 'searched_characters': len(text),
            'source_sha256': digest, 'accession': accession, 'filed': filed,
            'scope': 'Full saved NVIDIA filing, not live web search. Scores describe lexical relevance, not confidence or answer accuracy.',
            'no_match_means': 'No candidate matched this query; do not infer that the filing contains no relevant information.'}
    if not matches:
        result.update({'source_id': 'R0', 'source_url': url,
                       'section': 'Search record · zero candidate passages',
                       'evidence_type': 'retrieval_record_not_company_disclosure',
                       'quote': 'The lexical search for ' + repr(query.strip()) + ' returned zero candidate passages in this saved filing. This does not prove the filing lacks relevant information.',
                       'retrieval_method': 'Full saved filing searched using lexical ranking.',
                       'limitation': 'This record supports only a statement about the failed search. It supports no financial or business claim.'})
    return result


def validate_passage(source):
    raw = SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != source['source_sha256']:
        raise ValueError('The searched source has changed.')
    loc = source['locator']
    if raw.decode('utf-8')[loc['start']:loc['end']] != source['quote']:
        raise ValueError('The retrieved quotation does not match its location.')
    return True
