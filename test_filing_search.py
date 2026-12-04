"""Retrieval integrity, adversarial inputs and agent integration; no API requests."""
from pathlib import Path
import json
import unittest
from unittest.mock import patch
from filing_search import search_filing, validate_passage
from research_tools import execute_tool, get_financial_comparison
from research_brief import brief_html
from test_agent import FakeClient, completion
from agent import run_research

class FilingSearchTests(unittest.TestCase):
    def test_retrieves_unlisted_topic_with_exact_provenance(self):
        result = search_filing('customer concentration')
        self.assertTrue(result['matches'])
        source = result['matches'][0]
        self.assertIn('Concentration of Revenue', source['quote'])
        self.assertEqual(set(source['matched_terms']), {'customer','concentration'})
        self.assertTrue(validate_passage(source))
        corrupted = dict(source, quote='Invented quotation')
        with self.assertRaises(ValueError): validate_passage(corrupted)

    def test_rejects_changed_filing_and_tool_arguments(self):
        with patch('filing_search.SOURCE') as source:
            source.read_bytes.return_value = b'Unrelated report'
            with self.assertRaises(ValueError): search_filing('customer concentration')
        for arguments in ('{"query":"customer", "url":"https://example.com"}', '{"query":[]}', '{"query":""}'):
            self.assertIn('error', execute_tool('search_filing', arguments))

    def test_no_matches_is_retrieval_limit_not_absence_claim(self):
        result = search_filing('quantumwafflezz')
        self.assertEqual(result['matches'], [])
        self.assertEqual(result['source_id'], 'R0')
        self.assertIn('does not prove', result['quote'])
        self.assertEqual(result['evidence_type'], 'retrieval_record_not_company_disclosure')

    def test_agent_collects_search_sources_and_rejects_invented_id(self):
        request = completion(names=('search_filing',))
        request['choices'][0]['message']['tool_calls'][0]['function']['arguments'] = '{"query":"customer concentration"}'
        source = search_filing('customer concentration')['matches'][0]['source_id']
        result = run_research('What does the company disclose about customer concentration?',
                              FakeClient([request,completion('The filing discusses concentration of revenue [%s].' % source)]))
        self.assertIn(source, result['sources'])
        self.assertEqual(result['trace'][0]['tool'], 'search_filing')
        from parley_client import ParleyError
        with self.assertRaises(ParleyError):
            run_research('Customer concentration?', FakeClient([request,completion('Invented [S999999999].')]))

    def test_brief_escapes_answer_and_excludes_credentials(self):
        result = {'answer':'<script>alert(1)</script> [F1]', 'sources':{'F1':get_financial_comparison()},
                  'authorization':'PRIVATE', 'api_key':'PRIVATE'}
        html = brief_html('Question <img>',result)
        self.assertNotIn('<script>',html)
        self.assertIn('&lt;script&gt;',html)
        self.assertNotIn('PRIVATE',html)
        self.assertIn('Python-calculated facts',html)
        self.assertIn('233', html)

if __name__=='__main__':unittest.main()
