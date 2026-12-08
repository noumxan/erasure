import tempfile
import unittest
from pathlib import Path

from erasure.registry import RegistryError, find, load_registry, parse_company


class RegistryTest(unittest.TestCase):
    def test_bundled_registry_is_valid(self):
        companies = load_registry()
        self.assertGreaterEqual(len(companies), 5)
        ids = [c.id for c in companies]
        self.assertEqual(len(ids), len(set(ids)))

    def test_find_by_alias(self):
        companies = load_registry()
        self.assertEqual(find(companies, "instagram")[0].id, "meta")
        self.assertEqual(find(companies, "twitter")[0].id, "x")

    def test_exact_id_wins(self):
        self.assertEqual([c.id for c in find(load_registry(), "x")], ["x"])

    def test_missing_fields(self):
        with self.assertRaises(RegistryError):
            parse_company({"id": "acme", "name": "Acme"})

    def test_rejects_http(self):
        with self.assertRaises(RegistryError):
            parse_company({"id": "acme", "name": "Acme", "privacy_url": "http://acme.test"})

    def test_rejects_unknown_channel(self):
        with self.assertRaises(RegistryError):
            parse_company({"id": "acme", "name": "Acme", "privacy_url": "https://acme.test", "channels": ["fax"]})

    def test_id_must_match_filename(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "acme.toml").write_text('id = "other"\nname = "Acme"\nprivacy_url = "https://acme.test"\n')
            with self.assertRaises(RegistryError):
                load_registry(tmp)


if __name__ == "__main__":
    unittest.main()
