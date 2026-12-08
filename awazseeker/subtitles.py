"""Subtitle parsing, formatting, wrapping and cue splitting.

Supports SRT, WebVTT and plain text. Timings are preserved exactly
through transliteration; when a cue's text no longer fits the line
limits it is split into consecutive cues whose durations are divided
proportionally to their text length.
"""

import re
from dataclasses import dataclass, field


@dataclass
class Cue:
    start_ms: int
    end_ms: int
    text: str
    index: int = 0


_SRT_TIME_RE = re.compile(
    r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*"
    r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})")
_VTT_TIME_RE = re.compile(
    r"(?:(\d{1,2}):)?(\d{1,2}):(\d{2})\.(\d{1,3})\s*-->\s*"
    r"(?:(\d{1,2}):)?(\d{1,2}):(\d{2})\.(\d{1,3})")


def _to_ms(h, m, s, ms):
    return ((int(h or 0) * 60 + int(m)) * 60 + int(s)) * 1000 + int(
        str(ms).ljust(3, "0"))


def format_timestamp(ms, sep=","):
    ms = max(0, int(ms))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, milli = divmod(rem, 1000)
    return "%02d:%02d:%02d%s%03d" % (h, m, s, sep, milli)


def parse_srt(text):
    cues = []
    blocks = re.split(r"\n\s*\n", text.strip())
    for block in blocks:
        lines = [ln.rstrip() for ln in block.strip().splitlines() if ln.strip()]
        if not lines:
            continue
        time_idx = None
        for i, ln in enumerate(lines):
            if "-->" in ln:
                time_idx = i
                break
        if time_idx is None:
            continue
        m = _SRT_TIME_RE.search(lines[time_idx])
        if not m:
            continue
        start = _to_ms(m.group(1), m.group(2), m.group(3), m.group(4))
        end = _to_ms(m.group(5), m.group(6), m.group(7), m.group(8))
        body = "\n".join(lines[time_idx + 1:]).strip()
        cues.append(Cue(start, end, body))
    for i, c in enumerate(cues, 1):
        c.index = i
    return cues


def parse_vtt(text):
    cues = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i].strip()
        if "-->" in ln:
            m = _VTT_TIME_RE.search(ln)
            if m:
                start = _to_ms(m.group(1), m.group(2), m.group(3), m.group(4))
                end = _to_ms(m.group(5), m.group(6), m.group(7), m.group(8))
                body_lines = []
                i += 1
                while i < len(lines) and lines[i].strip():
                    body_lines.append(lines[i].rstrip())
                    i += 1
                cues.append(Cue(start, end, "\n".join(body_lines).strip()))
                continue
        i += 1
    for idx, c in enumerate(cues, 1):
        c.index = idx
    return cues


def parse_txt(text, cue_seconds=3.0):
    cues = []
    step = int(cue_seconds * 1000)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    for i, ln in enumerate(lines):
        cues.append(Cue(i * step, (i + 1) * step, ln, index=i + 1))
    return cues


def detect_format(text, filename=""):
    name = (filename or "").lower()
    if name.endswith(".srt"):
        return "srt"
    if name.endswith(".vtt"):
        return "vtt"
    if name.endswith(".txt"):
        return "txt"
    if text.lstrip().startswith("WEBVTT"):
        return "vtt"
    if _SRT_TIME_RE.search(text):
        return "srt"
    return "txt"


def parse_subtitles(text, fmt=None, filename="", cue_seconds=3.0):
    fmt = fmt or detect_format(text, filename)
    if fmt == "srt":
        return parse_srt(text), "srt"
    if fmt == "vtt":
        return parse_vtt(text), "vtt"
    return parse_txt(text, cue_seconds=cue_seconds), "txt"


def format_srt(cues):
    out = []
    for i, c in enumerate(cues, 1):
        out.append(str(i))
        out.append("%s --> %s" % (format_timestamp(c.start_ms, ","),
                                  format_timestamp(c.end_ms, ",")))
        out.append(c.text)
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def format_vtt(cues):
    out = ["WEBVTT", ""]
    for c in cues:
        out.append("%s --> %s" % (format_timestamp(c.start_ms, "."),
                                  format_timestamp(c.end_ms, ".")))
        out.append(c.text)
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def format_txt(cues):
    return "\n".join(c.text.replace("\n", " ") for c in cues) + "\n"


def format_subtitles(cues, fmt):
    if fmt == "srt":
        return format_srt(cues)
    if fmt == "vtt":
        return format_vtt(cues)
    return format_txt(cues)


def wrap_text(text, max_chars):
    """Wrap one cue's text into lines of at most max_chars (word-safe)."""
    words = text.replace("\n", " ").split()
    if not words:
        return [""]
    lines = []
    cur = ""
    for w in words:
        if len(w) > max_chars:
            # a single word longer than the line: hard-split it
            if cur:
                lines.append(cur)
                cur = ""
            while len(w) > max_chars:
                lines.append(w[:max_chars])
                w = w[max_chars:]
            cur = w
            continue
        cand = (cur + " " + w).strip()
        if len(cand) <= max_chars:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _chunk_words(words, max_chars, max_lines):
    """Group words into chunks that each wrap to <= max_lines lines."""
    chunks = []
    cur_words = []
    for w in words:
        trial = cur_words + [w]
        if len(wrap_text(" ".join(trial), max_chars)) <= max_lines:
            cur_words = trial
        else:
            if cur_words:
                chunks.append(cur_words)
            cur_words = [w]
    if cur_words:
        chunks.append(cur_words)
    return chunks


def split_cue(cue, max_chars, max_lines):
    """Split an over-long cue; durations divided by text share."""
    words = cue.text.replace("\n", " ").split()
    if not words:
        return [cue]
    chunks = _chunk_words(words, max_chars, max_lines)
    if len(chunks) == 1:
        return [Cue(cue.start_ms, cue.end_ms,
                    "\n".join(wrap_text(cue.text, max_chars)))]
    total_chars = sum(len(" ".join(c)) for c in chunks)
    duration = max(cue.end_ms - cue.start_ms, len(chunks) * 400)
    out = []
    cursor = cue.start_ms
    for i, chunk in enumerate(chunks):
        text = " ".join(chunk)
        if i == len(chunks) - 1:
            end = cue.start_ms + duration
        else:
            share = int(duration * len(text) / max(total_chars, 1))
            end = cursor + max(share, 400)
        out.append(Cue(cursor, end, "\n".join(wrap_text(text, max_chars))))
        cursor = end
    return out


@dataclass
class ProcessResult:
    cues: list = field(default_factory=list)
    cues_in: int = 0
    cues_out: int = 0
    splits: int = 0
    warnings: int = 0
    unmapped_chars: int = 0
    script: str = "roman"


def process_cues(cues, transliterate_fn, max_chars=42, max_lines=2,
                 capitalize=False):
    """Transliterate every cue, wrap and split to the line limits."""
    result = ProcessResult(cues_in=len(cues))
    new_cues = []
    for cue in cues:
        roman, stats = transliterate_fn(cue.text)
        result.unmapped_chars += stats.get("unmapped_chars", 0)
        if stats.get("script") not in (None, "roman"):
            result.script = stats["script"]
        roman = roman.strip()
        if not roman:
            result.warnings += 1
            continue
        if capitalize and roman:
            roman = roman[0].upper() + roman[1:]
        wrapped = wrap_text(roman, max_chars)
        if len(wrapped) <= max_lines:
            new_cues.append(Cue(cue.start_ms, cue.end_ms,
                                "\n".join(wrapped)))
        else:
            parts = split_cue(Cue(cue.start_ms, cue.end_ms, roman),
                              max_chars, max_lines)
            result.splits += len(parts) - 1
            new_cues.extend(parts)
    for i, c in enumerate(new_cues, 1):
        c.index = i
    result.cues = new_cues
    result.cues_out = len(new_cues)
    if result.unmapped_chars:
        result.warnings += 1
    return result
