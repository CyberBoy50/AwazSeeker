import unittest

from awazseeker.subtitles import (
    Cue, detect_format, format_srt, format_timestamp, format_txt,
    format_vtt, parse_srt, parse_subtitles, parse_txt, parse_vtt,
    process_cues, split_cue, wrap_text)
from awazseeker.transliterate import transliterate

SAMPLE_SRT = """1
00:00:00,000 --> 00:00:03,500
السلام علیکم دوستو، آج ہم ایک نئی ویڈیو بنائیں گے۔

2
00:00:03,500 --> 00:00:07,000
یہ کتاب بہت اچھی ہے۔
"""

SAMPLE_VTT = """WEBVTT

00:00:00.000 --> 00:00:03.500
नमस्ते दोस्तों

00:00:03.500 --> 00:00:07.000
यह किताब बहुत अच्छी है।
"""


class TestParsing(unittest.TestCase):
    def test_parse_srt_cues(self):
        cues = parse_srt(SAMPLE_SRT)
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[0].start_ms, 0)
        self.assertEqual(cues[0].end_ms, 3500)
        self.assertEqual(cues[1].start_ms, 3500)
        self.assertIn("السلام", cues[0].text)

    def test_parse_vtt_cues(self):
        cues = parse_vtt(SAMPLE_VTT)
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[1].end_ms, 7000)

    def test_parse_txt_synthetic_timings(self):
        cues = parse_txt("line one\nline two\n", cue_seconds=2.5)
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[0].end_ms, 2500)
        self.assertEqual(cues[1].start_ms, 2500)

    def test_detect_format_by_extension(self):
        self.assertEqual(detect_format("x", "a.srt"), "srt")
        self.assertEqual(detect_format("x", "a.vtt"), "vtt")
        self.assertEqual(detect_format("x", "a.txt"), "txt")

    def test_detect_format_by_content(self):
        self.assertEqual(detect_format(SAMPLE_VTT), "vtt")
        self.assertEqual(detect_format(SAMPLE_SRT), "srt")
        self.assertEqual(detect_format("just words"), "txt")

    def test_timestamp_formatting(self):
        self.assertEqual(format_timestamp(0, ","), "00:00:00,000")
        self.assertEqual(format_timestamp(3723456, "."), "01:02:03.456")


class TestRoundTrip(unittest.TestCase):
    def test_srt_round_trip_preserves_timings(self):
        cues = parse_srt(SAMPLE_SRT)
        out = format_srt(cues)
        cues2 = parse_srt(out)
        self.assertEqual([(c.start_ms, c.end_ms) for c in cues],
                         [(c.start_ms, c.end_ms) for c in cues2])
        self.assertEqual([c.text for c in cues], [c.text for c in cues2])

    def test_vtt_round_trip_preserves_timings(self):
        cues = parse_vtt(SAMPLE_VTT)
        out = format_vtt(cues)
        self.assertTrue(out.startswith("WEBVTT"))
        cues2 = parse_vtt(out)
        self.assertEqual([(c.start_ms, c.end_ms) for c in cues],
                         [(c.start_ms, c.end_ms) for c in cues2])

    def test_txt_output_one_line_per_cue(self):
        cues = [Cue(0, 1000, "hello\nworld"), Cue(1000, 2000, "again")]
        self.assertEqual(format_txt(cues), "hello world\nagain\n")


class TestWrapping(unittest.TestCase):
    def test_wrap_respects_max_chars(self):
        lines = wrap_text("one two three four five six seven", 10)
        self.assertTrue(all(len(ln) <= 10 for ln in lines))
        self.assertEqual(" ".join(lines), "one two three four five six seven")

    def test_wrap_long_word_hard_split(self):
        lines = wrap_text("abcdefghijklmnop", 5)
        self.assertEqual(lines, ["abcde", "fghij", "klmno", "p"])

    def test_wrap_empty(self):
        self.assertEqual(wrap_text("", 10), [""])


class TestSplitting(unittest.TestCase):
    def test_short_cue_not_split(self):
        parts = split_cue(Cue(0, 3000, "short text"), 42, 2)
        self.assertEqual(len(parts), 1)
        self.assertEqual(parts[0].start_ms, 0)
        self.assertEqual(parts[0].end_ms, 3000)

    def test_long_cue_split_preserves_span(self):
        text = " ".join("word%d" % i for i in range(40))
        parts = split_cue(Cue(1000, 11000, text), 20, 2)
        self.assertGreater(len(parts), 1)
        self.assertEqual(parts[0].start_ms, 1000)
        self.assertEqual(parts[-1].end_ms, 11000)
        for prev, nxt in zip(parts, parts[1:]):
            self.assertEqual(prev.end_ms, nxt.start_ms)
            self.assertGreater(nxt.end_ms, nxt.start_ms)

    def test_split_lines_within_limits(self):
        text = " ".join("word%d" % i for i in range(40))
        parts = split_cue(Cue(0, 20000, text), 20, 2)
        for p in parts:
            lines = p.text.split("\n")
            self.assertLessEqual(len(lines), 2)
            self.assertTrue(all(len(ln) <= 20 for ln in lines))


class TestProcessCues(unittest.TestCase):
    def test_timings_preserved_through_transliteration(self):
        cues, _ = parse_subtitles(SAMPLE_SRT, filename="x.srt")
        result = process_cues(cues, lambda t: transliterate(t))
        self.assertEqual([(c.start_ms, c.end_ms) for c in result.cues],
                         [(0, 3500), (3500, 7000)])
        self.assertIn("Assalam Alaikum", result.cues[0].text)
        self.assertEqual(result.script, "ur")
        self.assertEqual(result.warnings, 0)

    def test_capitalize_first_letter(self):
        cues = [Cue(0, 1000, "یہ کتاب ہے")]
        result = process_cues(cues, lambda t: transliterate(t),
                              capitalize=True)
        self.assertTrue(result.cues[0].text[0].isupper())

    def test_empty_cue_counts_warning(self):
        cues = [Cue(0, 1000, "   "), Cue(1000, 2000, "یہ کتاب ہے")]
        result = process_cues(cues, lambda t: transliterate(t))
        self.assertEqual(result.cues_out, 1)
        self.assertGreaterEqual(result.warnings, 1)

    def test_long_cue_split_counted(self):
        long_urdu = " ".join(["یہ کتاب بہت اچھی ہے"] * 6)
        cues = [Cue(0, 30000, long_urdu)]
        result = process_cues(cues, lambda t: transliterate(t),
                              max_chars=32, max_lines=2)
        self.assertGreater(result.cues_out, 1)
        self.assertGreater(result.splits, 0)
        self.assertEqual(result.cues[0].start_ms, 0)
        self.assertEqual(result.cues[-1].end_ms, 30000)


if __name__ == "__main__":
    unittest.main()
