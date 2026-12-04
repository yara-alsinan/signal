from pathlib import Path
import tempfile
import unittest
from research_notebook import save_note,list_notes,note_revisions
from history import save_research

class NotebookTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.db=Path(self.tmp.name)/'history.sqlite3'
        self.values=dict(title='Is growth converting into cash?',hypothesis='Cash collection may lag revenue.',supporting_evidence='Check the receivables passage.',contrary_evidence='',unknowns='Exact contribution remains unknown.',next_check='Compare the same period next year.',status='Investigating')
    def test_revisions_and_saved_evidence_link_survive_reopen(self):
        record=save_research('Question',dict(answer='Original [E1]',sources={'E1':{'quote':'Original quote'}}),self.db)
        note=save_note(self.values,record,db_path=self.db)
        updated=dict(self.values,status='Monitoring',unknowns='Timing not quantified.')
        save_note(updated,record,note,self.db)
        self.assertEqual(list_notes(self.db)[0]['research_id'],record)
        revisions=note_revisions(note,self.db);self.assertEqual(len(revisions),2)
        self.assertIn('Exact contribution remains unknown',revisions[1]['payload_json'])
    def test_rejects_missing_evidence_link_without_saving_note(self):
        with self.assertRaises(ValueError):save_note(self.values,999,db_path=self.db)
        self.assertEqual(list_notes(self.db),[])
    def test_only_explicit_fields_are_saved(self):
        save_note(dict(self.values,api_key='DO NOT STORE'),db_path=self.db)
        self.assertNotIn('DO NOT STORE',note_revisions(1,self.db)[0]['payload_json'])
if __name__=='__main__':unittest.main()
