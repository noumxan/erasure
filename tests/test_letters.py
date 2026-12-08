import unittest
from datetime import date

from erasure.letters import render_letter


class LettersTest(unittest.TestCase):
    def test_erasure_letter(self):
        text = render_letter(
            "erasure", "Spotify", "Ada Lovelace", "ada@example.com", ["Username: ada"], sent_on=date(2026, 12, 8)
        )
        self.assertIn("Article 17", text)
        self.assertIn("To the Data Protection Officer at Spotify", text)
        self.assertIn("- Username: ada", text)
        self.assertIn("08 January 2027", text)
        self.assertNotIn("{", text)

    def test_access_letter(self):
        text = render_letter("access", "Meta", "Ada", "ada@example.com", sent_on=date(2026, 12, 8))
        self.assertIn("Article 15", text)
        self.assertNotIn("{", text)

    def test_rejects_unknown_type(self):
        with self.assertRaises(ValueError):
            render_letter("rectify", "Meta", "Ada", "ada@example.com")

    def test_requires_name_and_email(self):
        with self.assertRaises(ValueError):
            render_letter("erasure", "Meta", " ", "ada@example.com")


if __name__ == "__main__":
    unittest.main()
