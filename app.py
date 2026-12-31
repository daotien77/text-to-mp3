"""FastAPI application for English Text to MP3 & IPA Studio."""

from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from services.ipa_service import text_to_ipa
from services.tts_service import (
    ALLOWED_VOICES,
    OUTPUTS_DIR,
    SPEED_OPTIONS,
    VOICE_CATALOG,
    synthesize_mp3,
    synthesize_preview_mp3,
    synthesize_word_mp3,
)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="Text to MP3 & IPA Studio", version="2.0.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class GenerateRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)
    voice_us: str = "en-US-AvaNeural"
    voice_gb: str = "en-GB-SoniaNeural"
    speed: float = Field(default=1.0, ge=0.5, le=1.75)


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/voices")
async def get_voices() -> dict:
    return {
        "voices": VOICE_CATALOG,
        "speeds": SPEED_OPTIONS,
        "default_voice": {
            "en-US": VOICE_CATALOG["en-US"][0]["id"],
            "en-GB": VOICE_CATALOG["en-GB"][0]["id"],
        },
    }


@app.get("/api/preview")
async def preview_voice(
    voice: str = Query(..., min_length=1),
    speed: float = Query(default=1.0, ge=0.5, le=1.75),
) -> FileResponse:
    if voice not in ALLOWED_VOICES:
        raise HTTPException(status_code=400, detail="Giọng đọc không hợp lệ.")

    try:
        preview_path = await synthesize_preview_mp3(voice=voice, speed=speed)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Không thể tạo âm thanh nghe thử. Vui lòng kiểm tra kết nối mạng. ({exc})",
        ) from exc

    return FileResponse(preview_path, media_type="audio/mpeg")


@app.get("/api/word-audio")
async def word_audio(
    word: str = Query(..., min_length=1, max_length=64),
    voice: str = Query(..., min_length=1),
    speed: float = Query(default=1.0, ge=0.5, le=1.75),
) -> FileResponse:
    if voice not in ALLOWED_VOICES:
        raise HTTPException(status_code=400, detail="Giọng đọc không hợp lệ.")

    cleaned = word.strip()
    if not cleaned or not any(ch.isalpha() for ch in cleaned):
        raise HTTPException(status_code=400, detail="Từ không hợp lệ.")

    try:
        audio_path = await synthesize_word_mp3(word=cleaned, voice=voice, speed=speed)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Không thể tạo âm thanh cho từ '{cleaned}'. ({exc})",
        ) from exc

    return FileResponse(audio_path, media_type="audio/mpeg")


@app.post("/api/generate")
async def generate(req: GenerateRequest) -> dict:
    cleaned_text = req.text.strip()
    if not cleaned_text:
        raise HTTPException(status_code=400, detail="Vui lòng nhập câu hoặc đoạn văn tiếng Anh.")

    selected_us = req.voice_us
    if selected_us not in ALLOWED_VOICES or ALLOWED_VOICES[selected_us] != "en-US":
        selected_us = VOICE_CATALOG["en-US"][0]["id"]

    selected_gb = req.voice_gb
    if selected_gb not in ALLOWED_VOICES or ALLOWED_VOICES[selected_gb] != "en-GB":
        selected_gb = VOICE_CATALOG["en-GB"][0]["id"]

    ipa_us = text_to_ipa(cleaned_text, accent="en-US")
    ipa_gb = text_to_ipa(cleaned_text, accent="en-GB")

    try:
        audio_us_path, audio_gb_path = await asyncio.gather(
            synthesize_mp3(text=cleaned_text, voice=selected_us, speed=req.speed),
            synthesize_mp3(text=cleaned_text, voice=selected_gb, speed=req.speed),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Không thể tạo âm thanh từ Edge TTS. Vui lòng kiểm tra kết nối mạng và thử lại. ({exc})",
        ) from exc

    return {
        "text": cleaned_text,
        "speed": req.speed,
        "word_count": ipa_us["word_count"],
        "pairs": {
            "en-US": {
                "accent": "en-US",
                "label": "Anh-Mỹ (en-US)",
                "voice": selected_us,
                "ipa": ipa_us["ipa"],
                "lines": ipa_us["lines"],
                "missing_words": ipa_us["missing_words"],
                "filename": audio_us_path.name,
                "audio_url": f"/api/audio/{audio_us_path.name}",
            },
            "en-GB": {
                "accent": "en-GB",
                "label": "Anh-Anh (en-GB)",
                "voice": selected_gb,
                "ipa": ipa_gb["ipa"],
                "lines": ipa_gb["lines"],
                "missing_words": ipa_gb["missing_words"],
                "filename": audio_gb_path.name,
                "audio_url": f"/api/audio/{audio_gb_path.name}",
            },
        },
    }


@app.get("/api/audio/{filename}")
async def get_audio(filename: str, download: int = Query(default=0)) -> FileResponse:
    if "/" in filename or "\\" in filename or ".." in filename or not filename.endswith(".mp3"):
        raise HTTPException(status_code=400, detail="Tên file không hợp lệ.")

    file_path = (OUTPUTS_DIR / filename).resolve()
    if not file_path.exists() or file_path.parent != OUTPUTS_DIR.resolve():
        raise HTTPException(status_code=404, detail="Không tìm thấy file âm thanh.")

    headers = {}
    if download == 1:
        headers["Content-Disposition"] = f'attachment; filename="{file_path.name}"'

    return FileResponse(file_path, media_type="audio/mpeg", headers=headers)
