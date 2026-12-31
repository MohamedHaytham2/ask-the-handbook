import unittest

import corpus
import retrieve


class RetrieveTests(unittest.TestCase):
    def test_known_questions_reach_the_right_entry(self):
        cases = {
            "how much does a monthly pass cost": "Joining",
            "what happens if the dock is full": "Full dock",
            "can I ride on the pavement": "Where you can ride",
            "how many hubs are there": "Number of hubs",
        }
        for question, title in cases.items():
            res = retrieve.answer(question)
            self.assertEqual(res["passages"][0]["title"], title, question)

    def test_off_topic_is_refused(self):
        res = retrieve.answer("how do I bake sourdough bread")
        self.assertTrue(res["refused"])
        self.assertEqual(res["passages"], [])

    def test_followup_borrows_the_previous_question(self):
        res = retrieve.answer("how much extra is it", history=["what are the bike types"])
        self.assertTrue(res["followup"])
        self.assertFalse(res["refused"])

    def test_corpus_is_well_formed(self):
        docs = corpus.documents()
        self.assertEqual(len(docs), 59)
        self.assertEqual(len({d["id"] for d in docs}), 59)
        for d in docs:
            self.assertTrue(d["title"] and d["text"] and d["topic"])

    def test_answer_is_taken_from_the_entry(self):
        res = retrieve.answer("how much is the deposit")
        self.assertFalse(res["refused"])
        self.assertIn(res["answer"].split(".")[0][:20], res["passages"][0]["text"])


if __name__ == "__main__":
    unittest.main()
