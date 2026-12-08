import io
import os
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from awazseeker import stt
from awazseeker.cli import main


class FakeSegment:
    def __init__(self, start, end, text):
        self.start = start
        self.end = end
        self.text = text


class FakeInfo:
    language = "ur"


def make_fake_faster_whisper():
    mod = types.ModuleType("faster_whisper")

    class WhisperModel:
        def __init__(self, model, device=None, compute_type=None):
            self.model = model

        def transcribe(self, path, language=None):
            segments = [
                FakeSegment(0.0, 2.5, "السلام علیکم دوستو"),
                FakeSegment(2.5, 5.0, "یہ کتاب بہت اچھی ہے"),
                FakeSegment(5.0, 5.5, "   "),
            ]
            return segments, FakeInfo()

    mod.WhisperModel = WhisperModel
    return mod


class TestBackendDetection(unittest.TestCase):
    def test_missing_backend_raises_with_hint(self):
        with mock.patch.dict(sys.modules,
                             {"faster_whisper": None, "whisper": None}):
            # importlib.import_module on a None entry raises ImportError
            with mock.patch.object(stt.importlib, "import_module",
                                   side_effect=ImportError("no")):
                self.assertIsNone(stt.detect_backend())
                with self.assertRaises(stt.BackendMissing) as ctx:
                    stt.transcribe_audio("x.wav")
                self.assertIn("pip install faster-whisper", str(ctx.exception))

    def test_faster_whisper_detected(self):
        fake = make_fake_faster_whisper()
        with mock.patch.dict(sys.modules, {"faster_whisper": fake}):
            self.assertEqual(stt.detect_backend(), "faster-whisper")


class TestTranscribePipeline(unittest.TestCase):
    def test_fake_backend_produces_roman_cues(self):
        fake = make_fake_faster_whisper()
        with mock.patch.dict(sys.modules, {"faster_whisper": fake}):
            cues, info = stt.transcribe_audio("voice.wav", lang="ur")
        self.assertEqual(info["backend"], "faster-whisper")
        self.assertEqual(info["language_detected"], "ur")
        self.assertEqual(info["segments_skipped"], 1)
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[0].start_ms, 0)
        self.assertEqual(cues[0].end_ms, 2500)
        self.assertEqual(cues[1].end_ms, 5000)


class TestTranscribeCommand(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.audio = os.path.join(self.tmp.name, "voice.wav")
        with open(self.audio, "wb") as fh:
            fh.write(b"RIFFfake")

    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_transcribe_with_fake_backend(self):
        fake = make_fake_faster_whisper()
        with mock.patch.dict(sys.modules, {"faster_whisper": fake}):
            code, out, _ = self.run_cli(
                ["transcribe", self.audio, "--lang", "ur"])
        # one empty segment skipped -> warning exit 1
        self.assertEqual(code, 1)
        self.assertIn("Assalam Alaikum dosto", out)
        self.assertIn("yeh kitab bohat achi hai", out)

    def test_transcribe_missing_backend_exit_2(self):
        with mock.patch.object(stt.importlib, "import_module",
                               side_effect=ImportError("no")):
            code, _, err = self.run_cli(["transcribe", self.audio])
        self.assertEqual(code, 2)
        self.assertIn("pip install faster-whisper", err)

    def test_transcribe_missing_file_exit_2(self):
        code, _, err = self.run_cli(
            ["transcribe", os.path.join(self.tmp.name, "nope.wav")])
        self.assertEqual(code, 2)
        self.assertIn("not found", err)


if __name__ == "__main__":
    unittest.main()
