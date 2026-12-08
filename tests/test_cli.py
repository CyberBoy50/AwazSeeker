import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from awazseeker.cli import main

URDU_SRT = """1
00:00:00,000 --> 00:00:03,500
السلام علیکم دوستو، آج ہم ایک نئی ویڈیو بنائیں گے۔

2
00:00:03,500 --> 00:00:07,000
یہ کتاب بہت اچھی ہے۔
"""

HINDI_TXT = "नमस्ते दोस्तों, आज हम एक नई वीडियो बनाएंगे।\n"


class CliTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def write(self, name, content):
        path = os.path.join(self.tmp.name, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)
        return path

    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()


class TestTransliterateCommand(CliTestCase):
    def test_srt_to_stdout(self):
        path = self.write("in.srt", URDU_SRT)
        code, out, _ = self.run_cli(["transliterate", path])
        self.assertEqual(code, 0)
        self.assertIn("Assalam Alaikum dosto", out)
        self.assertIn("00:00:03,500", out)

    def test_output_file(self):
        path = self.write("in.srt", URDU_SRT)
        out_path = os.path.join(self.tmp.name, "out.srt")
        code, _, err = self.run_cli(["transliterate", path, "-o", out_path])
        self.assertEqual(code, 0)
        with open(out_path, encoding="utf-8") as fh:
            self.assertIn("yeh kitab bohat achi hai", fh.read())

    def test_txt_to_srt_with_shorts_preset(self):
        path = self.write("in.txt", HINDI_TXT)
        code, out, _ = self.run_cli(
            ["transliterate", path, "--format", "srt", "--shorts"])
        self.assertEqual(code, 0)
        self.assertIn("00:00:00,000 --> 00:00:03,000", out)
        self.assertIn("Namaste dosto", out)  # capitalized by preset

    def test_json_report(self):
        path = self.write("in.srt", URDU_SRT)
        code, out, _ = self.run_cli(["transliterate", path, "--json"])
        self.assertEqual(code, 0)
        report = json.loads(out)
        self.assertEqual(report["tool"], "AwazSeeker")
        self.assertEqual(report["script"], "ur")
        self.assertEqual(report["cues_in"], 2)
        self.assertEqual(report["cues_out"], 2)
        self.assertIn("Assalam Alaikum", report["output"])

    def test_missing_file_exit_2(self):
        code, _, err = self.run_cli(
            ["transliterate", os.path.join(self.tmp.name, "nope.srt")])
        self.assertEqual(code, 2)
        self.assertIn("not found", err)

    def test_empty_file_exit_2(self):
        path = self.write("empty.txt", "   \n")
        code, _, _ = self.run_cli(["transliterate", path])
        self.assertEqual(code, 2)

    def test_script_override(self):
        path = self.write("in.txt", "ਇਹ ਕਿਤਾਬ ਚੰਗੀ ਹੈ\n")
        code, out, _ = self.run_cli(
            ["transliterate", path, "--script", "pa"])
        self.assertEqual(code, 0)
        self.assertIn("ih kitab changi hai", out)

    def test_max_chars_wrapping(self):
        path = self.write("in.srt", URDU_SRT)
        code, out, _ = self.run_cli(
            ["transliterate", path, "--max-chars", "20"])
        self.assertEqual(code, 0)
        for line in out.splitlines():
            if line and "-->" not in line and not line.isdigit():
                self.assertLessEqual(len(line), 20)


class TestDoctorAndVersion(CliTestCase):
    def test_doctor_runs(self):
        code, out, _ = self.run_cli(["doctor"])
        self.assertEqual(code, 0)
        self.assertIn("AwazSeeker", out)
        self.assertIn("Transliteration core: ready", out)

    def test_no_command_exit_2(self):
        code, _, _ = self.run_cli([])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
