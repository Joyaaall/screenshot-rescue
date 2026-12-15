"""Standard-library checks for the predeclared synthetic fixture collection."""
import importlib.util
import json
from pathlib import Path
import unittest

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


class FixtureTests(unittest.TestCase):
    def test_deterministic_metadata_size_and_labels(self):
        generator = FIXTURES / "generate.py"
        self.assertTrue(generator.is_file(), "Synthetic fixture generator has not been implemented")
        spec = importlib.util.spec_from_file_location("fixture_generator", generator)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        manifest, queries = module.build_metadata()
        self.assertEqual((manifest, queries), module.build_metadata())
        self.assertEqual(manifest["dataset_type"], "synthetic_ui_fixtures")
        self.assertIn("synthetic", manifest["disclosure"].lower())
        self.assertIn("not", manifest["disclosure"].lower())
        items = manifest["items"]
        expected = {f"s{i:02d}" for i in range(1, 25)}
        self.assertEqual(len(items), 24)
        self.assertEqual({item["id"] for item in items}, expected)
        self.assertEqual(len({item["file"] for item in items}), 24)
        for item in items:
            self.assertEqual(item["file"], f"images/{item['id']}.png")
            self.assertTrue(item["description"])
        self.assertGreaterEqual(len(queries["positive"]), 16)
        self.assertGreaterEqual(len(queries["negative"]), 2)
        all_queries = queries["positive"] + queries["negative"]
        self.assertEqual(len({q["id"] for q in all_queries}), len(all_queries))
        self.assertEqual({q["kind"] for q in queries["positive"]}, {"semantic", "exact", "visual"})
        for q in queries["positive"]:
            self.assertTrue(q["query"])
            self.assertTrue(q["relevant_ids"])
            self.assertTrue(set(q["relevant_ids"]) <= expected)
            self.assertEqual(len(q["relevant_ids"]), len(set(q["relevant_ids"])))
        for q in queries["negative"]:
            self.assertEqual(q["relevant_ids"], [])
        self.assertEqual(json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8")), manifest)
        self.assertEqual(json.loads((FIXTURES / "queries.json").read_text(encoding="utf-8")), queries)

    def test_rendered_collection_has_exactly_24_valid_png_headers(self):
        import struct
        images = sorted((FIXTURES / "images").glob("*.png"))
        self.assertEqual([p.name for p in images], [f"s{i:02d}.png" for i in range(1, 25)])
        for image in images:
            header = image.read_bytes()[:24]
            self.assertEqual(header[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(header[12:16], b"IHDR")
            self.assertEqual(struct.unpack(">II", header[16:24]), (1100, 760))


if __name__ == "__main__":
    unittest.main()
