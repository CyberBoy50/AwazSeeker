"""AwazSeeker command-line interface.

Exit codes: 0 = ok, 1 = completed with warnings (unmapped
characters, skipped empty segments), 2 = usage / environment error.
"""

import argparse
import json
import os
import sys

from . import __version__
from .stt import BackendMissing, detect_backend, transcribe_audio
from .subtitles import format_subtitles, parse_subtitles, process_cues
from .transliterate import transliterate

RESPONSIBLE_USE = (
    "Use AwazSeeker on audio and transcripts you own or have "
    "permission to process. Everything runs locally; nothing is "
    "uploaded anywhere."
)


def _add_caption_options(p):
    p.add_argument("--format", choices=["srt", "vtt", "txt"], default=None,
                   help="output format (default: same as input)")
    p.add_argument("--max-chars", type=int, default=42,
                   help="max characters per caption line (default 42)")
    p.add_argument("--max-lines", type=int, default=2,
                   help="max lines per caption cue (default 2)")
    p.add_argument("--shorts", action="store_true",
                   help="YouTube Shorts preset: 32 chars/line, 2 lines, "
                        "capitalized first letter")
    p.add_argument("--capitalize", action="store_true",
                   help="capitalize the first letter of each cue")
    p.add_argument("--json", action="store_true",
                   help="print a JSON report (includes converted output)")
    p.add_argument("-o", "--output", default=None,
                   help="write output to this file instead of stdout")


def _resolve_caption_options(args):
    max_chars = args.max_chars
    max_lines = args.max_lines
    capitalize = args.capitalize
    if args.shorts:
        if args.max_chars == 42:
            max_chars = 32
        max_lines = 2
        capitalize = True
    return max_chars, max_lines, capitalize


def _emit(args, output_text, report):
    if args.json:
        report = dict(report)
        report["output"] = output_text
        print(json.dumps(report, ensure_ascii=False, indent=2))
        if args.output:
            with open(args.output, "w", encoding="utf-8") as fh:
                fh.write(output_text)
        return
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(output_text)
        print("AwazSeeker: %d cue(s) in -> %d cue(s) out, %d split(s), "
              "%d warning(s). Wrote %s" % (
                  report["cues_in"], report["cues_out"], report["splits"],
                  report["warnings"], args.output), file=sys.stderr)
    else:
        sys.stdout.write(output_text)
        print("AwazSeeker: %d cue(s) in -> %d cue(s) out, %d split(s), "
              "%d warning(s)." % (
                  report["cues_in"], report["cues_out"], report["splits"],
                  report["warnings"]), file=sys.stderr)


def cmd_transliterate(args):
    if not os.path.isfile(args.input):
        print("error: input file not found: %s" % args.input,
              file=sys.stderr)
        return 2
    with open(args.input, encoding="utf-8") as fh:
        text = fh.read()
    cues, in_fmt = parse_subtitles(text, filename=args.input,
                                   cue_seconds=args.cue_seconds)
    if not cues:
        print("error: no cues or text lines found in %s" % args.input,
              file=sys.stderr)
        return 2
    max_chars, max_lines, capitalize = _resolve_caption_options(args)
    result = process_cues(
        cues,
        lambda t: transliterate(t, script=args.script),
        max_chars=max_chars, max_lines=max_lines, capitalize=capitalize)
    out_fmt = args.format or in_fmt
    output_text = format_subtitles(result.cues, out_fmt)
    report = {
        "tool": "AwazSeeker", "version": __version__,
        "command": "transliterate", "input": args.input,
        "input_format": in_fmt, "output_format": out_fmt,
        "script": result.script, "cues_in": result.cues_in,
        "cues_out": result.cues_out, "splits": result.splits,
        "warnings": result.warnings,
        "unmapped_chars": result.unmapped_chars,
    }
    _emit(args, output_text, report)
    return 1 if result.warnings else 0


def cmd_transcribe(args):
    if not os.path.isfile(args.audio):
        print("error: audio file not found: %s" % args.audio,
              file=sys.stderr)
        return 2
    try:
        cues, info = transcribe_audio(args.audio, lang=args.lang,
                                      model=args.model)
    except BackendMissing as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    if not cues:
        print("error: transcription produced no speech segments",
              file=sys.stderr)
        return 1
    max_chars, max_lines, capitalize = _resolve_caption_options(args)
    result = process_cues(
        cues,
        lambda t: transliterate(t, script=args.script),
        max_chars=max_chars, max_lines=max_lines, capitalize=capitalize)
    warnings = result.warnings + (1 if info["segments_skipped"] else 0)
    out_fmt = args.format or "srt"
    output_text = format_subtitles(result.cues, out_fmt)
    report = {
        "tool": "AwazSeeker", "version": __version__,
        "command": "transcribe", "input": args.audio,
        "output_format": out_fmt, "script": result.script,
        "backend": info["backend"], "model": info["model"],
        "language_requested": info["language_requested"],
        "language_detected": info["language_detected"],
        "cues_in": result.cues_in, "cues_out": result.cues_out,
        "splits": result.splits, "warnings": warnings,
        "unmapped_chars": result.unmapped_chars,
    }
    _emit(args, output_text, report)
    return 1 if warnings else 0


def cmd_doctor(args):
    backend = detect_backend()
    print("AwazSeeker %s" % __version__)
    print("Python: %s" % sys.version.split()[0])
    print("Transliteration core: ready (Urdu, Hindi, Punjabi -> Roman; "
          "standard library only)")
    if backend:
        print("Speech-to-text backend: %s (local, no cloud)" % backend)
    else:
        print("Speech-to-text backend: NOT installed — text/subtitle "
              "commands work; audio transcription needs "
              "`pip install faster-whisper`")
    print(RESPONSIBLE_USE)
    return 0


def build_parser():
    p = argparse.ArgumentParser(
        prog="awazseeker",
        description="AwazSeeker — Urdu/Hindi/Punjabi speech and "
                    "transcripts in Roman script, fully local.")
    p.add_argument("--version", action="version",
                   version="AwazSeeker %s" % __version__)
    sub = p.add_subparsers(dest="command")

    t = sub.add_parser(
        "transliterate",
        help="convert a transcript or subtitle file to Roman script")
    t.add_argument("input", help="input .srt, .vtt or .txt file")
    t.add_argument("--script", choices=["auto", "ur", "hi", "pa"],
                   default="auto", help="source script (default auto)")
    t.add_argument("--cue-seconds", type=float, default=3.0,
                   help="seconds per cue when input is plain text and "
                        "output needs timings (default 3.0)")
    _add_caption_options(t)
    t.set_defaults(func=cmd_transliterate)

    s = sub.add_parser(
        "transcribe",
        help="transcribe audio locally (needs a Whisper backend), "
             "then convert to Roman script")
    s.add_argument("audio", help="audio file (wav/mp3/m4a/ogg/...)")
    s.add_argument("--lang", choices=["ur", "hi", "pa", "auto"],
                   default="auto", help="spoken language (default auto)")
    s.add_argument("--script", choices=["auto", "ur", "hi", "pa"],
                   default="auto",
                   help="script of the transcript (default auto)")
    s.add_argument("--model", default="small",
                   help="Whisper model size (default small)")
    _add_caption_options(s)
    s.set_defaults(func=cmd_transcribe)

    d = sub.add_parser("doctor", help="check what is ready on this machine")
    d.set_defaults(func=cmd_doctor)
    return p


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 2
    return args.func(args)
