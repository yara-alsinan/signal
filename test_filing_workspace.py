"""Synthetic fixtures verify ingestion/isolation, not successful live SEC downloads."""
from pathlib import Path
import json,tempfile,unittest
from filing_workspace import ingest_report,load_report,list_reports,compare_reports,ReportText
from filing_search import search_filing
from agent import run_research
from test_agent import FakeClient,completion
from history import save_research,load_research
from research_brief import brief_html

NEW='0001045810-26-000099'
def metadata():
 return json.dumps({'cik':'1045810','filings':{'recent':{'accessionNumber':[NEW],'form':['10-Q'],'filingDate':['2026-11-25'],'reportDate':['2026-10-25'],'primaryDocument':['nvda-20261025.htm']}}}).encode()
def report(extra=''):
 return ('NVIDIA CORPORATION FORM 10-Q For the quarter ended October 25, 2026. '+('Customer concentration remains a risk. A limited set of customers accounts for meaningful revenue. '+extra)*20).encode()
class WorkspaceReportTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.db=Path(self.tmp.name)/'notes.sqlite3'
 def test_ingest_preserves_baseline_and_is_idempotent(self):
  ingest_report(metadata(),report(),NEW,self.db);ingest_report(metadata(),report(),NEW,self.db)
  self.assertEqual(len(list_reports(self.db)),2)
  self.assertEqual(load_report(NEW,self.db)['origin'],'user_imported_file')
  with self.assertRaises(ValueError):ingest_report(metadata(),report('Changed'),NEW,self.db)
  self.assertNotIn('Changed',load_report(NEW,self.db)['text'])
 def test_mismatched_identity_and_metadata_fail(self):
  for raw in (report().replace(b'NVIDIA CORPORATION',b'OTHER CORPORATION'),report().replace(b'October 25, 2026',b'July 26, 2026')):
   with self.assertRaises(ValueError):ingest_report(metadata(),raw,NEW,self.db)
  self.assertEqual(len(list_reports(self.db)),1)
 def test_comparison_keeps_report_scopes_and_warns_about_ranking(self):
  ingest_report(metadata(),report(),NEW,self.db)
  result=compare_reports('0001045810-26-000075',NEW,'customer concentration',self.db)
  self.assertEqual(result['before']['filed'],'2026-08-26');self.assertEqual(result['after']['filed'],'2026-11-25')
  self.assertIn('retrieval',result['limitation'])
  self.assertNotEqual(result['before']['matches'][0]['source_id'],result['after']['matches'][0]['source_id'])
 def test_imported_agent_does_not_offer_baseline_calculation_tool(self):
  ingest_report(metadata(),report(),NEW,self.db);workspace=load_report(NEW,self.db)
  request=completion(names=('search_filing',));request['choices'][0]['message']['tool_calls'][0]['function']['arguments']='{"query":"customer concentration"}'
  source=search_filing('customer concentration',document=workspace)['matches'][0]['source_id']
  class WorkspaceClient(FakeClient):
   def complete(self,messages,tools,first=False):
    self.offered=[t['function']['name'] for t in tools]
    return super().complete(messages,tools,first)
  client=WorkspaceClient([request,completion(json.dumps({'finding_ids':[],'evidence':[{'source_id':source,'passage_index':0}],'conclusion':'partial'}))])
  result=run_research('What changed in customer concentration?',client,workspace=workspace)
  self.assertEqual(client.offered,['search_filing','submit_evidence_selection'])
  self.assertNotIn('get_financial_comparison',client.offered)
  self.assertEqual(result['filing_context']['filed'],'2026-11-25')
  rid=save_research('Question',result,self.db);saved=load_research(rid,self.db)['result']
  self.assertEqual(saved['filing_context']['accession'],NEW)
  self.assertIn('2026-11-25',brief_html('Question',saved))
  self.assertNotIn('fixed NVIDIA filing',client.requests[0][0][0]['content'])
 def test_html_active_content_not_in_searchable_text(self):
  parser=ReportText();parser.feed('<html><head><script>secret script</script></head><body>NVIDIA <b>report</b><style>hidden style</style> visible</body></html>')
  text=' '.join(parser.parts);self.assertNotIn('secret script',text);self.assertNotIn('hidden style',text);self.assertIn('visible',text)
if __name__=='__main__':unittest.main()
