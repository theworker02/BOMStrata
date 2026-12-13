import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = [HERE / name for name in ["before.json", "after.json"]]


class CommandTests(unittest.TestCase):
    def invoke(self, first=FILES[0]):
        return subprocess.run(
            [sys.executable, HERE / "bomstrata.py", first, *FILES[1:]],
            capture_output=True,
            check=False,
            text=True,
            timeout=10,
        )

    def test_example(self):
        run = self.invoke()
        self.assertEqual(run.returncode, 0, run.stderr)
        result = json.loads(run.stdout)
        self.assertEqual(
            result["changes"],
            [
                {
                    "component": ["library", "", "demo"],
                    "added": ["3"],
                    "removed": ["1"],
                    "retained": ["2"],
                }
            ],
        )

    def test_missing(self):
        with tempfile.TemporaryDirectory() as folder:
            missing = Path(folder) / "missing"
            self.assertEqual(self.invoke(missing).returncode, 2)
            self.assertFalse(missing.exists())

    def test_directory(self):
        self.assertEqual(self.invoke(HERE).returncode, 2)

    def test_invalid(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad"
            path.write_bytes(b'{"bomFormat":"CycloneDX","components":[{}]}')
            run = self.invoke(path)
            self.assertEqual(run.returncode, 2)
            self.assertFalse(run.stdout)
            self.assertNotIn("Traceback", run.stderr)

    def test_empty(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "empty"
            path.write_bytes(b"")
            self.assertEqual(self.invoke(path).returncode, 2)
