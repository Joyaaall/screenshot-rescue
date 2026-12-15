"""Tests for the small, deterministic retrieval baseline."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class KeywordTests(unittest.TestCase):
    def test_keyword_search_ranks_the_matching_ocr_text_first(self):
        import retrieval
        self.assertEqual(
            retrieval.keyword_rank('python installation error',
                {'a': 'Grocery bill total 500', 'b': 'Python installation error: permission denied'})[0],
            'b',
        )


class AmountTests(unittest.TestCase):
    def test_explicit_amount_requires_matching_whole_amount(self):
        import retrieval
        texts = {'a': 'Paid INR 850 to Rahul', 'b': 'Paid INR 1850 to Rahul',
                 'c': 'Reference 850', 'd': 'Total Rs. 850.00', 'e': 'Paid INR 850.50'}
        self.assertEqual(retrieval.amount_candidates('payment ₹850', texts), ['a', 'd'])


class FusionTests(unittest.TestCase):
    def test_shared_match_wins_and_filter_never_widens(self):
        import retrieval
        lists = [['a', 'b', 'b'], ['c', 'b']]
        self.assertEqual(retrieval.fuse(lists)[0], 'b')
        self.assertEqual(retrieval.fuse(lists, allowed=[]), [])
        self.assertEqual(retrieval.fuse(lists, allowed=['c']), ['c'])
        self.assertEqual(retrieval.fuse([['b', 'b'], ['a']]), ['a', 'b'])


class EvaluationTests(unittest.TestCase):
    def test_metrics_use_labels_and_keep_negatives_out_of_positive_denominator(self):
        import retrieval
        labels = [{'id': 'q1', 'relevant_ids': ['b']}, {'id': 'q2', 'relevant_ids': ['z']}]
        self.assertEqual(retrieval.metrics(labels, {'q1': ['a', 'b'], 'q2': ['x']}),
                         {'queries': 2, 'hits_at_1': 0, 'hits_at_5': 1,
                          'hit_rate_at_5': 0.5, 'mrr_at_5': 0.25})
        self.assertEqual(retrieval.keyword_rank('nothing', {'a': ''}), [])
        self.assertIsNone(retrieval.amount_candidates('reference 850', {'a': '850'}))


if __name__ == '__main__':
    unittest.main()
