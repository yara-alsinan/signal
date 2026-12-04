"""Evidence-first gates: real local tools, simulated model selections, no credentials."""
import json
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from agent import run_research
from evidence_answer import render_selection, FINDINGS
from research_tools import get_financial_comparison, get_cash_flow_evidence, get_topic_evidence
from test_agent import FakeClient, completion
from parley_client import ParleyError
from history import save_research, load_research


def selection(findings=(), evidence=(), conclusion='partial'):
    return json.dumps({'finding_ids':list(findings),'evidence':list(evidence),'conclusion':conclusion})


class EvidenceAnswerTests(unittest.TestCase):
    def setUp(self):
        self.sources={'F1':get_financial_comparison(),'E1':get_cash_flow_evidence(),
                      'E2':get_topic_evidence('profitability'),'E3':get_topic_evidence('eps')}

    def test_financial_prose_is_computed_not_generated(self):
        result=render_selection(selection(FINDINGS),self.sources)
        answer=result['answer']
        self.assertIn('163.6%) was higher than net-income growth (161.1%)',answer)
        self.assertIn('-233 million',answer)
        self.assertIn('2026-04-27 through 2026-07-26 (three months)',answer)
        self.assertIn('177,837 × 1,000,000 = 177,837,000,000 USD',answer)
        self.assertNotIn('Q3 fiscal 2026',answer)
        self.assertNotIn('widening',answer)

    def test_json_envelope_does_not_allow_extra_prose(self):
        raw=selection(['revenue_change'])
        self.assertEqual(render_selection(raw,self.sources),render_selection('```json\n'+raw+'\n```',self.sources))
        with self.assertRaises(ValueError):render_selection('An invented cause.\n```json\n'+raw+'\n```',self.sources)

    def test_whole_original_quote_selected_without_rate_paraphrase(self):
        result=render_selection(selection(['operating_margin_change'],[{'source_id':'E2','passage_index':1}]),self.sources)
        self.assertIn(self.sources['E2']['passages'][1]['quote'],result['answer'])
        self.assertNotIn('R&D expenses grew 120%',result['answer'])

    def test_management_evidence_and_honest_unknown_remain_distinct(self):
        quote=[{'source_id':'E1','passage_index':0}]
        supported=render_selection(selection(evidence=quote,conclusion='supported'),self.sources)
        unknown=render_selection(selection(evidence=quote,conclusion='not_established'),self.sources)
        self.assertIn(self.sources['E1']['quote'],supported['answer'])
        self.assertIn('does not establish the requested conclusion',unknown['answer'])
        self.assertIn(self.sources['E1']['limitation'],unknown['answer'])

    def test_free_prose_invented_quote_source_or_index_fails_closed(self):
        bad=[
            'Buy the stock [F1].',
            json.dumps({'finding_ids':[],'evidence':[],'conclusion':'supported','explanation':'Invented cause'}),
            selection(evidence=[{'source_id':'E1','passage_index':0,'quote':'Invented quote'}]),
            selection(evidence=[{'source_id':'E999','passage_index':0}]),
            selection(evidence=[{'source_id':'E2','passage_index':99}]),
            selection(evidence=[{'source_id':'E1','passage_index':True}]),
            selection(['invented_metric']),
            selection(),
        ]
        for raw in bad:
            with self.subTest(raw=raw),self.assertRaises(ValueError):render_selection(raw,self.sources)
        with self.assertRaises(ValueError):render_selection(selection(['revenue_change']),{'E1':self.sources['E1']})

    def test_agent_default_and_history_preserve_selection_provenance(self):
        final=completion(names=('submit_evidence_selection',))
        final['choices'][0]['message']['tool_calls'][0]['function']['arguments']=selection(['cash_vs_revenue'],[{'source_id':'E1','passage_index':0}])
        class SelectionClient(FakeClient):
            def complete(self,messages,tools,first=False):
                self.offered=[tool['function']['name'] for tool in tools]
                return super().complete(messages,tools,first)
        client=SelectionClient([completion(names=('get_financial_comparison','get_cash_flow_evidence')),final])
        with patch('parley_client.load_local_key',side_effect=AssertionError('Forbidden')) as key:
            result=run_research('Did cash flow keep pace?',client)
            key.assert_not_called()
        self.assertEqual(result['answer_format'],'evidence_first_v1')
        self.assertEqual(result['model_requests'],2)
        self.assertIn('submit_evidence_selection',client.offered)
        self.assertTrue(client.requests[0][1])
        self.assertFalse(client.requests[1][1])
        with tempfile.TemporaryDirectory() as folder:
            db=Path(folder)/'test.sqlite3'
            rid=save_research('Question',result,db)
            saved=load_research(rid,db)['result']
            self.assertEqual(saved['evidence_selection'],result['evidence_selection'])
            self.assertEqual(saved['answer_format'],'evidence_first_v1')

    def test_agent_recovers_from_prose_without_showing_unsupported_claim(self):
        client=FakeClient([completion(names=('get_cash_flow_evidence',)),
                           completion('Longer payment terms caused the full gap [E1].')])
        result=run_research('What caused the cash-flow gap?',client)
        self.assertEqual(result['selection_method'],'fallback_from_retrieved_tools')
        self.assertNotIn('caused the full gap',result['answer'])
        self.assertIn(self.sources['E1']['quote'],result['answer'])

    def test_same_batch_retrieval_is_executed_before_selection(self):
        batch=completion(names=('submit_evidence_selection','get_financial_comparison'))
        batch['choices'][0]['message']['tool_calls'][0]['function']['arguments']=selection(['revenue_change'])
        result=run_research('Revenue change?',FakeClient([batch]))
        self.assertIn('$177.837B',result['answer'])
        self.assertEqual(result['trace'][0]['tool'],'get_financial_comparison')

    def test_bad_finding_recovers_using_retrieved_facts(self):
        batch=completion(names=('get_financial_comparison','submit_evidence_selection'))
        batch['choices'][0]['message']['tool_calls'][1]['function']['arguments']=selection(['bad-id'])
        result=run_research('Revenue?',FakeClient([batch]))
        self.assertEqual(result['selection_method'],'fallback_from_retrieved_tools')
        self.assertIn('$177.837B',result['answer'])
        self.assertNotIn('bad-id',result['answer'])

    def test_zero_match_is_a_retrieval_limit_not_company_evidence(self):
        result=render_selection(selection(conclusion='not_established'),{'R0':{'quote':'No matches'}})
        self.assertIn('does not prove the topic is absent',result['answer'])
        with self.assertRaises(ValueError):
            render_selection(selection(evidence=[{'source_id':'R0','passage_index':0}]),{'R0':{'quote':'No matches'}})
