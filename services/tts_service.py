"""Edge TTS service for generating native-sounding en-US and en-GB MP3 audio."""

from __future__ import annotations

import hashlib
import re
import time
from pathlib import Path
from typing import Dict, List, Literal

import edge_tts

Accent = Literal["en-US", "en-GB"]

ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUTS_DIR = ROOT_DIR / "outputs"
PREVIEWS_DIR = OUTPUTS_DIR / "previews"
WORDS_DIR = OUTPUTS_DIR / "words"
MAX_CACHED_FILES = 50

PREVIEW_TEXT: Dict[Accent, str] = {
    "en-US": "Hello! This is a sample of my American English voice.",
    "en-GB": "Hello! This is a sample of my British English voice.",
}

VOICE_CATALOG: Dict[Accent, List[Dict[str, str]]] = {
    "en-US": [
        {"id": "en-US-AvaNeural", "label": "Ava (Nữ – Tự nhiên, rõ ràng)", "gender": "Female"},
        {"id": "en-US-AndrewNeural", "label": "Andrew (Nam – Trầm ấm, tự nhiên)", "gender": "Male"},
        {"id": "en-US-JennyNeural", "label": "Jenny (Nữ – Thân thiện, chuẩn học thuật)", "gender": "Female"},
        {"id": "en-US-GuyNeural", "label": "Guy (Nam – Tin tức, dứt khoát)", "gender": "Male"},
        {"id": "en-US-AriaNeural", "label": "Aria (Nữ – Biểu cảm)", "gender": "Female"},
        {"id": "en-US-BrianNeural", "label": "Brian (Nam – Tự tin, mạch lạc)", "gender": "Male"},
    ],
    "en-GB": [
        {"id": "en-GB-SoniaNeural", "label": "Sonia (Nữ – Chuẩn Anh-Anh)", "gender": "Female"},
        {"id": "en-GB-RyanNeural", "label": "Ryan (Nam – Chuẩn Anh-Anh)", "gender": "Male"},
        {"id": "en-GB-LibbyNeural", "label": "Libby (Nữ – Nhẹ nhàng, rõ chữ)", "gender": "Female"},
    ],
}

ALLOWED_VOICES = {
    v["id"]: accent
    for accent, voices in VOICE_CATALOG.items()
    for v in voices
}

SPEED_OPTIONS = [0.5, 0.75, 1.0, 1.25, 1.5]


def speed_to_rate(speed: float) -> str:
    """Convert multiplier like 0.75 / 1.0 / 1.25 into Edge TTS rate string."""
    pct = round((speed - 1.0) * 100)
    if pct >= 0:
        return f"+{pct}%"
    return f"{pct}%"


def _slugify(text: str, max_len: int = 36) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9\s-]", "", text).strip().lower()
    slug = re.sub(r"[-\s]+", "-", cleaned)[:max_len].strip("-")
    return slug or "speech"


def _cleanup_old_files() -> None:
    if not OUTPUTS_DIR.exists():
        return
    files = sorted(
        OUTPUTS_DIR.glob("*.mp3"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for old_file in files[MAX_CACHED_FILES:]:
        try:
            old_file.unlink(missing_ok=True)
        except OSError:
            pass


async def synthesize_mp3(
    text: str,
    voice: str = "en-US-AvaNeural",
    speed: float = 1.0,
) -> Path:
    """Generate an MP3 file in outputs/ and return its path."""
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    rate = speed_to_rate(speed)
    slug = _slugify(text)
    accent_tag = "uk" if voice.startswith("en-GB") else "us"
    digest = hashlib.sha1(f"{text}|{voice}|{rate}".encode("utf-8")).hexdigest()[:8]
    timestamp = int(time.time())
    filename = f"{slug}-{accent_tag}-{digest}-{timestamp}.mp3"
    output_path = OUTPUTS_DIR / filename

    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await communicate.save(str(output_path))

    _cleanup_old_files()
    return output_path


async def synthesize_preview_mp3(
    voice: str,
    speed: float = 1.0,
) -> Path:
    """Generate (or return cached) short preview MP3 for a voice."""
    PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    accent: Accent = ALLOWED_VOICES.get(voice, "en-US")
    rate = speed_to_rate(speed)
    rate_tag = rate.replace("+", "p").replace("-", "m").replace("%", "")
    preview_path = PREVIEWS_DIR / f"preview-{voice}-{rate_tag}.mp3"

    if preview_path.exists() and preview_path.stat().st_size > 0:
        return preview_path

    communicate = edge_tts.Communicate(
        text=PREVIEW_TEXT[accent],
        voice=voice,
        rate=rate,
    )
    await communicate.save(str(preview_path))
    return preview_path


async def synthesize_word_mp3(
    word: str,
    voice: str,
    speed: float = 1.0,
) -> Path:
    """Generate (or return cached) single-word MP3 for interactive IPA playback."""
    WORDS_DIR.mkdir(parents=True, exist_ok=True)
    cleaned = word.strip()
    rate = speed_to_rate(speed)
    accent_tag = "uk" if voice.startswith("en-GB") else "us"
    slug = _slugify(cleaned, max_len=24)
    digest = hashlib.sha1(f"{cleaned.lower()}|{voice}|{rate}".encode("utf-8")).hexdigest()[:8]
    word_path = WORDS_DIR / f"word-{slug}-{accent_tag}-{digest}.mp3"

    if word_path.exists() and word_path.stat().st_size > 0:
        return word_path

    communicate = edge_tts.Communicate(text=cleaned, voice=voice, rate=rate)
    await communicate.save(str(word_path))
    return word_path
