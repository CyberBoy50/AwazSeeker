# AwazSeeker

**Urdu, Hindi and Punjabi speech and transcripts — in Roman script, fully local.**

Whisper transcribes Urdu into Arabic script and Hindi into Devanagari. Most Pakistani and Indian creators actually write — and their viewers actually read — Roman Urdu and Roman Hindi. AwazSeeker converts transcripts and subtitle files into natural Roman script with timings preserved, and can drive a local Whisper backend to transcribe audio first. No cloud, no API key, no uploads.

- **Three scripts → Roman** — Urdu (Arabic script) → Roman Urdu, Hindi (Devanagari) → Roman Hindi, Punjabi (Gurmukhi) → Roman Punjabi, with automatic script detection per word
- **1,140-word common-word dictionary** (466 Urdu, 391 Hindi, 283 Punjabi) so high-frequency words romanize exactly the way people write them: ہے → `hai`, में → `mein`, ਵਿੱਚ → `vich`
- **Subtitle pipeline** — SRT, WebVTT and plain text in/out, timings preserved exactly, caption wrapping to your line limits, over-long cues split with durations divided proportionally
- **Shorts preset** — `--shorts` gives 32-char lines, 2 lines per cue, capitalized first letter, ready for YouTube Shorts / Reels captions
- **Optional local speech-to-text** — if `faster-whisper` or `openai-whisper` is installed, `transcribe` runs it on your machine and romanizes the result; if not, it tells you exactly what to install instead of pretending
- **Zero dependencies for the core** — Python 3.10+ standard library only; the transliteration and subtitle pipeline need no `pip install` at all
- **CI-friendly** — text or JSON report, exit codes `0` ok / `1` warnings / `2` usage error

## Honest architecture (read this first)

AwazSeeker ships **no speech-recognition model**. Real speech-to-text needs a Whisper backend, which is not part of the Python standard library, so:

- The **transliteration core is built in** and works immediately: mapping tables for the three scripts plus the common-word dictionary, written from scratch in this repo.
- **Audio transcription is optional**: install `faster-whisper` (recommended, CPU-friendly) or `openai-whisper` and AwazSeeker drives it locally. Without a backend, `transcribe` exits with code 2 and the exact install command. It never uploads audio anywhere.

## Upstream

AwazSeeker is an independent upgrade inspired by **[vaheedsk36/roman-indic-whisper](https://github.com/vaheedsk36/roman-indic-whisper)** (MIT License) — a local speech-to-text server that returns Roman script for Hindi and several Indic languages. The upstream needs a whisper.cpp server plus a local Ollama model for Hindi romanization, targets macOS/Docker, and has no Urdu path. AwazSeeker keeps the "speech in, Roman out" idea and rebuilds it as a dependency-free Python tool: rule-based romanization with a common-word dictionary (no LLM needed), an added **Urdu (Arabic-script) → Roman Urdu** path and Punjabi (Gurmukhi) support, a full SRT/VTT caption pipeline with wrapping and cue splitting, and an optional faster-whisper backend that runs anywhere Python does. **No upstream code is copied** — every mapping table, dictionary entry and subtitle routine here is original.

## Quick start (step by step)

You need: Python 3.10 or newer. Nothing else for transliteration — no `pip install`, no API key.

**Step 1 — Download the tool**

```bash
git clone https://github.com/CyberBoy50/AwazSeeker.git
cd AwazSeeker
```

**Step 2 — Check it runs**

```bash
python3 -m awazseeker --version
```

You should see:

```
AwazSeeker 1.0.0
```

**Step 3 — Run the included example (Urdu subtitles → Roman Urdu)**

```bash
python3 -m awazseeker transliterate examples/sample_urdu.srt
```

You should see:

```
1
00:00:00,000 --> 00:00:03,500
Assalam Alaikum dosto, aaj hum ek nai
video banayen ge.

2
00:00:03,500 --> 00:00:07,000
yeh kitab bohat achi hai aur zindagi
khoobsurat hai.

3
00:00:07,000 --> 00:00:10,500
mehnat se kamyabi milti hai, yeh baat
hamesha yaad rakho.

4
00:00:10,500 --> 00:00:14,000
mere paas 5 kitabein hain aur mein roz
parhta hoon.
```

Timings are unchanged; the Urdu digit ۵ became `5`. A one-line summary (`4 cue(s) in -> 4 cue(s) out, 0 split(s), 0 warning(s)`) is printed to stderr.

**Step 4 — Try the Shorts preset on the Hindi sample**

```bash
python3 -m awazseeker transliterate examples/sample_hindi.txt --format srt --shorts
```

You should see timed, capitalized, Shorts-sized cues:

```
1
00:00:00,000 --> 00:00:03,000
Namaste dosto, aaj hum ek nai
video banayenge.

2
00:00:03,000 --> 00:00:06,000
Yeh kitab bohat achi hai aur
zindagi khoobsurat hai.
```

**Step 5 — Run it on your own file**

```bash
python3 -m awazseeker transliterate my_captions.srt -o my_captions_roman.srt
```

Works with `.srt`, `.vtt` and `.txt` input. Add `--json` for a machine-readable report, `--max-chars 32 --max-lines 2` for custom caption sizing, or `--script ur|hi|pa` to force a script instead of auto-detection.

**Step 6 (optional) — Transcribe audio**

Check what your machine has:

```bash
python3 -m awazseeker doctor
```

If it says the backend is NOT installed, install one and transcribe:

```bash
pip install faster-whisper
python3 -m awazseeker transcribe voice_note.ogg --lang ur --shorts -o captions.srt
```

The Whisper model downloads once on first use; after that, transcription runs fully offline on your machine.

## Commands

### `transliterate INPUT`

Convert a transcript/subtitle file to Roman script.

| Option | Meaning |
|---|---|
| `--script auto\|ur\|hi\|pa` | source script (default: auto-detect per word) |
| `--format srt\|vtt\|txt` | output format (default: same as input) |
| `--max-chars N` | max characters per caption line (default 42) |
| `--max-lines N` | max lines per cue; longer cues are split (default 2) |
| `--shorts` | Shorts preset: 32 chars, 2 lines, capitalized |
| `--capitalize` | capitalize the first letter of each cue |
| `--cue-seconds S` | seconds per cue when plain-text input needs timings (default 3.0) |
| `--json` | print a JSON report including the converted output |
| `-o FILE` | write to a file instead of stdout |

### `transcribe AUDIO`

Transcribe audio with a local Whisper backend, then romanize. Accepts all caption options above, plus:

| Option | Meaning |
|---|---|
| `--lang ur\|hi\|pa\|auto` | spoken language hint (default auto) |
| `--model NAME` | Whisper model size (default `small`) |

### `doctor`

Reports Python version, transliteration readiness, and whether a speech-to-text backend is installed.

## How the romanization works

1. **Script detection** per word (Arabic block → Urdu, Devanagari → Hindi, Gurmukhi → Punjabi); Roman words pass through unchanged, so mixed text like `یہ video بہت اچھی ہے` works.
2. **Common-word dictionary first** — 1,140 high-frequency words with exact Roman spellings, because Urdu/Hindi omit short vowels and letter mapping alone cannot know that ہے is `hai` or में is `mein`.
3. **Mapping tables** — full letter/matra tables per script, including Urdu aspiration digraphs (بھ → `bh`, چھ → `chh`), Devanagari conjuncts (ज्ञ → `gy`, क्ष → `ksh`), nukta letters (ज़ → `z`), Punjabi addak gemination (ਪੱਕਾ → `pakka`), final-schwa deletion (कमल → `kamal`), and digit/punctuation normalization (۵ → `5`, ؟ → `?`, । → `.`).
4. **Vowel insertion (Urdu)** — where the script omits a vowel between consonants, a readable `a` is inserted; word-final clusters stay intact (`dost`, `waqt`).

## Tests

```bash
python3 -m unittest discover -s tests
```

90 tests, all passing: Urdu/Hindi/Punjabi dictionary words and sentences, syllable-engine rules (matras, virama, nukta, addak, schwa deletion), script detection, SRT/VTT round-trips with timing preservation, wrapping, cue splitting, CLI exit codes, JSON reports, and the Whisper backend wiring (tested with a fake backend module; real transcription needs the optional package).

## Known limits

- **Rule-based romanization is approximate for rare words.** Urdu and Hindi omit short vowels, so an uncommon word outside the dictionary may come out readable but not perfectly spelled (e.g. an unusual name). High-frequency words are exact; a quick human glance at names is still wise. This is inherent to script conversion without a language model.
- **Speech-to-text quality depends on the Whisper model.** `small` is fast on CPU; `medium`/`large-v3` are more accurate for Urdu/Hindi but slower and need more RAM. AwazSeeker reports the detected language in its JSON report.
- **One language per audio file** is assumed for `--lang`; `auto` detects the dominant language. Code-switched audio (Urdu + English sentences) transcribes as Whisper hears it; Roman words in the transcript pass through unchanged.
- **No diarization** (speaker labels) and no translation — AwazSeeker romanizes the language spoken; it does not translate Urdu to English.
- Caption splitting divides a cue's duration proportionally to text length; it does not re-time against the audio waveform.

## Responsible use

AUTHORIZED USE ONLY — transcribe and transliterate audio and transcripts you own or have permission to process (your own videos, voice notes, client work with consent). Everything runs locally on your machine; AwazSeeker uploads nothing anywhere.

## License

MIT — see [LICENSE](LICENSE). Inspired by vaheedsk36/roman-indic-whisper (MIT); no upstream code is included.
