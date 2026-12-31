import json
from pathlib import Path
import tempfile
import unittest

from scripts.docs.translation_pipeline.manifest import sync


class ManifestTests(unittest.TestCase):
    def test_sync_records_units_for_incremental_runs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result = {
                "units": [
                    {"id": "u1", "source_path": "docs/a.md", "source_sha256": "source"}
                ],
                "translations": [{"id": "u1", "target": "Mål"}],
            }
            report = sync(root, "nl", result, "content")
            data = json.loads((root / "i18n/translation-manifests/nl.json").read_text())
            self.assertEqual(report["units"], 1)
            self.assertEqual(data["source_branch"], "content")
            self.assertFalse(data["units"]["u1"]["reviewed"])


if __name__ == "__main__":
    unittest.main()
