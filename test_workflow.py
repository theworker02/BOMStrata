import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import bomstrata_analysis as feature

ROOT = Path(__file__).resolve().parent


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def save(self, data, filename="input.json"):
        path = self.folder / filename
        path.write_text(json.dumps(data), encoding="utf8")
        return path

    def invoke(self, *extra):
        return subprocess.run(
            [
                sys.executable,
                *["bomstrata.py", "v1.json", "v2.json", "--routes"],
                *extra,
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
        )

    def test_exact_ceiling(self):
        run = self.invoke("--limit", "largest_impact=1")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)["routes"]["largest_impact"], 1)

    def test_multiple_checks(self):
        run = self.invoke("--limit", "largest_impact=1", "--limit", "largest_impact=0")
        self.assertEqual(run.returncode, 1, run.stderr)
        self.assertEqual(
            [r["passed"] for r in json.loads(run.stdout)["checks"]], [True, False]
        )

    def test_invalid_ceiling(self):
        for arg in (
            "missing=2",
            "largest_impact=nan",
            "largest_impact=inf",
            "largest_impact",
        ):
            run = self.invoke("--limit", arg)
            self.assertEqual(run.returncode, 2)
            self.assertNotIn("Traceback", run.stderr)
            self.assertFalse(run.stdout)

    def test_diamond(self):
        children = {"r": {"a", "b"}, "a": {"c"}, "b": {"c"}}
        parents = {"a": {"r"}, "b": {"r"}, "c": {"a", "b"}}
        _, dom = feature.dominators("r", children, parents)
        self.assertEqual(dom["c"], {"r", "c"})

    def test_cycle(self):
        children = {"r": {"a"}, "a": {"b"}, "b": {"a"}}
        _, dom = feature.dominators("r", children, {"a": {"b", "r"}, "b": {"a"}})
        self.assertEqual(dom["b"], {"r", "a", "b"})

    def test_bypass(self):
        doc = json.loads((ROOT / "v2.json").read_text())
        doc["dependencies"][0]["dependsOn"].append("codec")
        r = feature.routes(ROOT / "v1.json", self.save(doc))
        self.assertEqual(r["largest_impact"], 0)
        self.assertEqual(r["added_edges"], [("app", "codec")])
