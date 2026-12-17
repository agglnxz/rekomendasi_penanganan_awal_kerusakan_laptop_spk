import unittest

from src.text_processing import jaccard_similarity, tokenize


class TextProcessingTests(unittest.TestCase):
    def test_negated_power_is_not_positive_power(self):
        self.assertEqual(tokenize("Laptop will not power on"), {"not_power"})
        self.assertEqual(tokenize("Laptop powers on"), {"power"})
        self.assertEqual(jaccard_similarity("Laptop will not power on", "Laptop powers on"), 0.0)

    def test_indonesian_negated_power_is_normalized(self):
        self.assertEqual(tokenize("Laptop tidak menyala"), {"not_power"})
        self.assertEqual(tokenize("Laptop menyala"), {"power"})
        self.assertEqual(jaccard_similarity("Laptop tidak menyala", "Laptop menyala"), 0.0)

    def test_negated_charging_is_distinct(self):
        self.assertIn("not_charge", tokenize("Battery is not charging"))
        self.assertIn("charge", tokenize("Battery charges normally"))
        self.assertNotIn("not", tokenize("Battery is not charging"))

    def test_synonyms_are_normalized(self):
        self.assertEqual(
            tokenize("Laptop overheating and fan is noisy"),
            tokenize("Laptop too hot and fan is noisy"),
        )
        self.assertEqual(
            tokenize("Screen flickering"),
            tokenize("Display flickers"),
        )

    def test_html_and_whitespace_cleaning(self):
        self.assertEqual(tokenize("Laptop&nbsp;will not power on"), {"not_power"})


if __name__ == "__main__":
    unittest.main()
