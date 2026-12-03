import tempfile
from pathlib import Path
import unittest
from history import save_research, load_research, list_research


class HistoryTests(unittest.TestCase):
    def test_persistence_replay_and_revised_answer(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "history.sqlite3"
            result = {"answer": "A saved finding [F1]", "sources": {"F1": {"accession": "original"}},
                      "total_tokens": 10, "headers": "not research output"}
            first = save_research("Question", result, path)
            # Reading uses a fresh connection: persistence does not depend on session state.
            self.assertEqual(load_research(first, path)["result"]["answer"], result["answer"])
            self.assertNotIn("headers", load_research(first, path)["result"])
            result["total_tokens"] = 20
            self.assertEqual(first, save_research("Question", result, path))
            result["answer"] = "A revised finding [F1]"
            second = save_research("Question", result, path)
            self.assertNotEqual(first, second)
            self.assertEqual(len(list_research(path)), 2)
            self.assertEqual(load_research(first, path)["result"]["answer"], "A saved finding [F1]")
            self.assertEqual(load_research(second, path)["review_status"], "unreviewed")

    def test_missing_history_is_empty_and_failed_answer_is_not_saved(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "history.sqlite3"
            self.assertEqual(list_research(path), [])
            with self.assertRaises(ValueError):
                save_research("Question", {"answer": "Incomplete"}, path)
            self.assertFalse(path.exists())
