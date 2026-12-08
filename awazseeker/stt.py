"""Optional local speech-to-text via a Whisper backend.

AwazSeeker's core is standard-library only and ships NO speech
recognition model. If the user installs faster-whisper (recommended)
or openai-whisper, this module drives it locally — no cloud, no API
key, audio never leaves the machine. Without a backend, transcribe
commands fail with a clear install message instead of pretending.
"""

import importlib

from .subtitles import Cue

INSTALL_HINT = (
    "No local Whisper backend is installed, so AwazSeeker cannot "
    "transcribe audio yet.\n"
    "Install one (faster-whisper is recommended, CPU-friendly):\n"
    "    pip install faster-whisper\n"
    "or:\n"
    "    pip install openai-whisper\n"
    "Then run the same command again. The model downloads once from "
    "Hugging Face on first use; after that everything runs offline.\n"
    "Text and subtitle transliteration needs no backend and works now."
)

_LANG_MAP = {"ur": "ur", "hi": "hi", "pa": "pa", "auto": None}


class BackendMissing(Exception):
    pass


def detect_backend():
    """Return 'faster-whisper', 'openai-whisper' or None."""
    for module, name in (("faster_whisper", "faster-whisper"),
                         ("whisper", "openai-whisper")):
        try:
            importlib.import_module(module)
            return name
        except ImportError:
            continue
    return None


def _segments_to_cues(segments):
    cues = []
    skipped = 0
    for seg in segments:
        if isinstance(seg, dict):
            start, end, text = seg["start"], seg["end"], seg["text"]
        else:
            start, end, text = seg.start, seg.end, seg.text
        text = (text or "").strip()
        if not text:
            skipped += 1
            continue
        cues.append(Cue(int(round(start * 1000)), int(round(end * 1000)),
                        text))
    for i, c in enumerate(cues, 1):
        c.index = i
    return cues, skipped


def transcribe_audio(path, lang="auto", model="small"):
    """Transcribe an audio file locally. Returns (cues, info).

    Raises BackendMissing when no Whisper backend is installed.
    """
    language = _LANG_MAP.get(lang)
    backend = detect_backend()
    if backend is None:
        raise BackendMissing(INSTALL_HINT)
    if backend == "faster-whisper":
        fw = importlib.import_module("faster_whisper")
        whisper_model = fw.WhisperModel(model, device="cpu",
                                        compute_type="int8")
        segments, info = whisper_model.transcribe(path, language=language)
        cues, skipped = _segments_to_cues(list(segments))
        detected = getattr(info, "language", None)
    else:
        whisper = importlib.import_module("whisper")
        whisper_model = whisper.load_model(model)
        result = whisper_model.transcribe(path, language=language)
        cues, skipped = _segments_to_cues(result.get("segments", []))
        detected = result.get("language")
    return cues, {
        "backend": backend,
        "model": model,
        "language_requested": lang,
        "language_detected": detected,
        "segments_skipped": skipped,
    }
