import json
import subprocess
import sys
import tempfile
import unittest
from html import unescape
from pathlib import Path

from report_view import export_report, render

ROOT = Path(__file__).resolve().parent


class ReportTests(unittest.TestCase):
    def test_escape(self):
        payload = json.dumps({"example": "</pre><script>alert(1)</script> & @@ICON@@"})
        page = render(payload)
        self.assertNotIn("<script>alert", page)
        self.assertEqual(
            unescape(page.split('<pre id="raw">')[1].split("</pre>")[0]), payload
        )

    def test_exclusive_creation(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "test.html"
            dest.write_bytes(b"original")
            with self.assertRaises(FileExistsError):
                export_report(dest, "{}")
            self.assertEqual(dest.read_bytes(), b"original")
            with self.assertRaises(ValueError):
                export_report(dest.with_suffix(".txt"), "{}")

    def test_failed_check_still_exports(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "test.html"
            run = subprocess.run(
                [
                    sys.executable,
                    *["bomstrata.py", "v1.json", "v2.json", "--routes"],
                    "--html",
                    dest,
                    "--limit",
                    "largest_impact=0",
                ],
                capture_output=True,
                cwd=ROOT,
                check=False,
                text=True,
                timeout=15,
            )
            self.assertEqual(run.returncode, 1, run.stderr)
            self.assertFalse(json.loads(run.stdout)["checks"][0]["passed"])
            self.assertIn("data:image/svg+xml;base64,", dest.read_text(encoding="utf8"))
