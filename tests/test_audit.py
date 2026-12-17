import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from audit import audit


def report(text, required=()):
    return audit(io.StringIO(text, newline=""), required)


class AuditTests(unittest.TestCase):
    def test_empty_input_rejected(self):
        with self.assertRaisesRegex(ValueError, "header"):
            report("")

    def test_duplicate_headers_rejected(self):
        with self.assertRaisesRegex(ValueError, "unique"):
            report("id, id\n1,2\n")

    def test_blank_header_rejected(self):
        with self.assertRaisesRegex(ValueError, "non-empty"):
            report("id, \n1,2\n")

    def test_unknown_required_column_rejected(self):
        with self.assertRaisesRegex(ValueError, "not found"):
            report("id,name\n1,Ana\n", ("email",))

    def test_clean_dataset_passes(self):
        result = report("id,name\n1,Ana\n2,Bo\n", ("id", "name"))
        self.assertTrue(result["passed"])
        self.assertEqual(result["rows"], 2)
        self.assertEqual(result["columns"][1]["distinct_nonblank"], 2)

    def test_header_only_dataset(self):
        result = report("id,name\n", ("id",))
        self.assertTrue(result["passed"])
        self.assertEqual(result["rows"], 0)

    def test_detects_normalized_duplicates_missing_required_and_width(self):
        result = report("id,name\n1,Ana\n 1 , Ana \n2, \n3\n4,Bo,Extra\n", ("name",))
        self.assertEqual(result["rows"], 5)
        self.assertEqual(result["valid_width_rows"], 3)
        self.assertEqual(result["invalid_width_rows"], 2)
        self.assertEqual(result["duplicate_rows"], 1)
        self.assertEqual(result["rows_missing_required"], 1)
        self.assertEqual(result["columns"][1]["blank"], 1)
        self.assertFalse(result["passed"])

    def test_quoted_commas_and_newlines(self):
        result = report('id,note\n1,"first, second"\n2,"line one\nline two"\n')
        self.assertTrue(result["passed"])
        self.assertEqual(result["rows"], 2)

    def test_blank_optional_column_is_not_gate_failure(self):
        result = report("id,note\n1,\n", ("id",))
        self.assertTrue(result["passed"])
        self.assertEqual(result["columns"][1]["blank"], 1)

    def test_cli_quality_exit_and_bom(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "records.csv"
            source.write_text("id,name\n1,\n", encoding="utf-8-sig")
            before = source.read_bytes()
            command = [sys.executable, "audit.py", str(source), "--required", "name", "--fail-on-issues"]
            proc = subprocess.run(command, text=True, capture_output=True)
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertFalse(json.loads(proc.stdout)["passed"])
            self.assertEqual(source.read_bytes(), before)

    def test_cli_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run([sys.executable, "audit.py", str(Path(tmp) / "missing.csv")], text=True, capture_output=True)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("Audit error:", proc.stderr)

    def test_cli_malformed_quoted_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "bad.csv"
            source.write_text('id,note\n1,"unterminated\n', encoding="utf-8")
            proc = subprocess.run([sys.executable, "audit.py", str(source)], text=True, capture_output=True)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("Audit error:", proc.stderr)


if __name__ == "__main__":
    unittest.main()
