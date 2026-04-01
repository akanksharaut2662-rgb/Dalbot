MAX_SCORE = 1.0
ZERO_SCORE = 0.0
VEC_A = [1.0, 2.0, 3.0]
VEC_B = [2.0, 4.0, 6.0]
ORTHO_A = [1.0, 0.0, 0.0]
ORTHO_B = [0.0, 1.0, 0.0]
"""
TDD tests for RAG semantic search (keyword scoring, cosine similarity, category inference).
Run from project root: python -m unittest test.test_rag_semantic_search
"""

import sys
import os
import unittest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# Import module and test private helpers used by search()
from rag import search_service as sem


class TestKeywordScore(unittest.TestCase):
    """Tests for _keyword_score: overlap and phrase bonus."""

    def test_full_overlap_high_score(self):
        query = "computer science program"
        text = "The computer science program offers courses in algorithms and systems."
        score = sem._keyword_score(query, text)
        self.assertGreater(score, 0.5)
        self.assertLessEqual(score, MAX_SCORE)

    def test_no_overlap_returns_zero(self):
        query = "xyz unknown words"
        text = "Dalhousie University offers many programs."
        score = sem._keyword_score(query, text)
        self.assertEqual(score, ZERO_SCORE)

    def test_phrase_match_bonus(self):
        query = "graduate admissions"
        text = "Information about graduate admissions can be found here."
        score = sem._keyword_score(query, text)
        self.assertGreater(score, 0.0)

    def test_empty_query_zero(self):
        self.assertEqual(sem._keyword_score("", "some text"), ZERO_SCORE)

    def test_short_words_ignored(self):
        # Words of length <= 2 are filtered out in query
        query = "a b cs"
        text = "cs degree"
        score = sem._keyword_score(query, text)
        self.assertGreaterEqual(score, 0.0)


class TestCosineSimilarity(unittest.TestCase):
    """Tests for _cosine_similarity between two vectors."""

    def test_identical_vectors_one(self):
        v = [1.0, 0.0, 0.0]
        self.assertAlmostEqual(sem._cosine_similarity(v, v), MAX_SCORE, places=5)

    def test_orthogonal_vectors_zero(self):
        self.assertAlmostEqual(
            sem._cosine_similarity(ORTHO_A, ORTHO_B),
            ZERO_SCORE,
            places=5
        )

    def test_same_direction_positive(self):
        self.assertAlmostEqual(
            sem._cosine_similarity(VEC_A, VEC_B),
            MAX_SCORE,
            places=5
        )

    def test_empty_vectors_zero(self):
        self.assertEqual(sem._cosine_similarity([], [1, 2, 3]), ZERO_SCORE)
        self.assertEqual(sem._cosine_similarity([1, 2], []), ZERO_SCORE)

    def test_mismatched_length_zero(self):
        self.assertEqual(sem._cosine_similarity([1, 2], [1, 2, 3]), ZERO_SCORE)


class TestInferCategory(unittest.TestCase):
    """Tests for _infer_category based on URL path."""

    def test_admission_url_admissions(self):
        self.assertEqual(sem._infer_category("https://dal.ca/admission/apply"), "Admissions")
        self.assertEqual(sem._infer_category("https://dal.ca/apply"), "Admissions")

    def test_program_url_programs(self):
        self.assertEqual(sem._infer_category("https://dal.ca/program/cs"), "Programs")
        self.assertEqual(sem._infer_category("https://dal.ca/academic/degrees"), "Programs")

    def test_fee_url_fees(self):
        self.assertEqual(sem._infer_category("https://dal.ca/fee/tuition"), "Fees")
        self.assertEqual(sem._infer_category("https://dal.ca/finance"), "Fees")

    def test_graduate_url_grad_studies(self):
        self.assertEqual(sem._infer_category("https://dal.ca/graduate"), "Graduate Studies")

    def test_scholarship_url(self):
        self.assertEqual(sem._infer_category("https://dal.ca/scholarship"), "Scholarships")
        self.assertEqual(sem._infer_category("https://dal.ca/bursary"), "Scholarships")

    def test_housing_url_housing(self):
        self.assertEqual(sem._infer_category("https://dal.ca/housing"), "Housing")
        self.assertEqual(sem._infer_category("https://dal.ca/residence"), "Housing")

    def test_campus_url_campus(self):
        self.assertEqual(sem._infer_category("https://dal.ca/campus/map"), "Campus")

    def test_unknown_url_general(self):
        self.assertEqual(sem._infer_category("https://dal.ca/news"), "General")


if __name__ == "__main__":
    unittest.main()
