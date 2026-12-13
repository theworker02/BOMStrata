import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import bomstrata as app

ROOT = Path(__file__).resolve().parent


class AdvancedTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "input"

    def save(self, obj):
        self.path.write_text(json.dumps(obj), encoding="utf8")
        return self.path

    def test_command(self):
        proc = subprocess.run(
            [sys.executable, *["bomstrata.py", "v1.json", "v2.json", "--impact"]],
            cwd=ROOT,
            capture_output=True,
            check=False,
            text=True,
            timeout=10,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)["impact"]
        self.assertEqual(
            result["added"]["changes"][0]["root_path"], ["app", "parser", "codec"]
        )

    def test_cycle(self):
        doc = json.loads((ROOT / "v2.json").read_text())
        doc["dependencies"][-1]["dependsOn"] = ["parser", "missing"]
        report = app.impact(ROOT / "v1.json", self.save(doc))["added"]
        self.assertEqual(report["unresolved"], ["missing"])
        self.assertEqual(report["changes"][0]["consumers"], ["app", "parser"])

    def test_duplicate_ref(self):
        doc = json.loads((ROOT / "v2.json").read_text())
        doc["components"] *= 2
        with self.assertRaises(ValueError):
            app.graph_index(self.save(doc))
