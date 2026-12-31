"""Offline IPA transcription service supporting en-US and en-GB."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Literal, Tuple

try:
    import eng_to_ipa as _eng_to_ipa
except ImportError:
    _eng_to_ipa = None

Accent = Literal["en-US", "en-GB"]

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"

_DICT_FILES: Dict[Accent, Path] = {
    "en-US": DATA_DIR / "en_US.txt",
    "en-GB": DATA_DIR / "en_UK.txt",
}

_LOADED_DICTS: Dict[Accent, Dict[str, str]] = {}

# Matches words (including internal apostrophes/hyphens), numbers, punctuation, or whitespace.
_TOKEN_RE = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)*(?:-[A-Za-z]+(?:['’][A-Za-z]+)*)*|\d+|[^\w\s]+|\s+")
_WORD_RE = re.compile(r"^[A-Za-z]+(?:['’][A-Za-z]+)*(?:-[A-Za-z]+(?:['’][A-Za-z]+)*)*$")

# Keep sentence punctuation minimal/clean inside IPA output
_STRIP_PUNCT = set("\"'“”‘’()[]{}«»")

# Natural weak forms for common function words in connected speech
_WEAK_FORMS: Dict[str, str] = {
    "a": "ə",
    "an": "ən",
    "the": "ðə",
}

# Match a single vowel nucleus (diphthongs first, then monophthongs + length mark)
_SYLLABLE_RE = re.compile(r"(?:eɪ|aɪ|ɔɪ|aʊ|oʊ|əʊ|ɪə|eə|ʊə|[iɪeɛæɑɒɔʊuʌəɐɝɚ])ː?")


def _normalize_ipa(ipa: str) -> str:
    """Normalize IPA symbols to learner-friendly dictionary style."""
    ipa = ipa.replace("/", "").replace("ɹ", "r").replace("ɫ", "l").strip()
    # Strip stress marks on monosyllabic words (keep them on multi-syllable words)
    if len(_SYLLABLE_RE.findall(ipa)) <= 1:
        ipa = ipa.replace("ˈ", "").replace("ˌ", "")
    return ipa


def _clean_ipa_entry(raw: str) -> str:
    """Take the primary pronunciation from TSV entries like '/ə/, /eɪ/' or '/ðə, ði/'."""
    first = raw.split(",")[0].strip()
    return _normalize_ipa(first)


def _load_dict(accent: Accent) -> Dict[str, str]:
    if accent in _LOADED_DICTS:
        return _LOADED_DICTS[accent]

    mapping: Dict[str, str] = {}
    path = _DICT_FILES[accent]
    if path.exists():
        with path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or "\t" not in line:
                    continue
                word, pron = line.split("\t", 1)
                cleaned = _clean_ipa_entry(pron)
                if cleaned:
                    mapping[word.lower()] = cleaned

    _LOADED_DICTS[accent] = mapping
    return mapping


def _fallback_eng_to_ipa(word: str) -> str | None:
    if _eng_to_ipa is None:
        return None
    converted = _eng_to_ipa.convert(word)
    if not converted or "*" in converted:
        return None
    return converted.strip()


def _lookup_single_word(word: str, accent: Accent) -> Tuple[str | None, bool]:
    """Return (ipa_str, found)."""
    normalized = word.lower().replace("’", "'")
    if normalized in _WEAK_FORMS:
        return _WEAK_FORMS[normalized], True

    primary_dict = _load_dict(accent)

    if normalized in primary_dict:
        return primary_dict[normalized], True

    # Handle simple plural/possessive or straight vs curly apostrophes
    if normalized.endswith("'s") and normalized[:-2] in primary_dict:
        base = primary_dict[normalized[:-2]]
        return f"{base}z", True

    if accent == "en-US":
        fb = _fallback_eng_to_ipa(normalized)
        if fb:
            return fb, True
    else:
        # For en-GB, fall back to en-US dict first, then eng-to-ipa
        us_dict = _load_dict("en-US")
        if normalized in us_dict:
            return us_dict[normalized], True
        fb = _fallback_eng_to_ipa(normalized)
        if fb:
            return fb, True

    return None, False


def _transcribe_word(word: str, accent: Accent) -> Tuple[str, bool]:
    """Transcribe a word, supporting hyphenated compounds."""
    ipa, found = _lookup_single_word(word, accent)
    if found and ipa is not None:
        return ipa, True

    if "-" in word:
        parts = word.split("-")
        ipa_parts: List[str] = []
        all_found = True
        for part in parts:
            if not part:
                continue
            part_ipa, part_found = _lookup_single_word(part, accent)
            if part_found and part_ipa is not None:
                ipa_parts.append(part_ipa)
            else:
                ipa_parts.append(part.lower())
                all_found = False
        return "-".join(ipa_parts), all_found

    return word.lower(), False


def _transcribe_line(line: str, accent: Accent) -> Tuple[str, List[Dict[str, object]], int, List[str]]:
    tokens = _TOKEN_RE.findall(line)
    out: List[str] = []
    structured: List[Dict[str, object]] = []
    word_count = 0
    missing: List[str] = []

    for tok in tokens:
        if tok.isspace():
            if structured and structured[-1]["type"] != "space":
                out.append(" ")
                structured.append({"type": "space", "text": " "})
            continue
        if _WORD_RE.match(tok):
            word_count += 1
            ipa, found = _transcribe_word(tok, accent)
            out.append(ipa)
            structured.append({
                "type": "word",
                "word": tok,
                "ipa": ipa,
                "found": found,
            })
            if not found and tok not in missing:
                missing.append(tok)
        elif tok.isdigit():
            out.append(tok)
            structured.append({"type": "number", "text": tok})
        else:
            # Remove quote/bracket wrappers; keep gentle pauses like commas/periods if present
            cleaned = "".join(ch for ch in tok if ch not in _STRIP_PUNCT)
            if cleaned in {".", ",", "!", "?", ";", ":"}:
                # Remove space right before punctuation
                if structured and structured[-1]["type"] == "space":
                    structured.pop()
                out.append(cleaned)
                structured.append({"type": "punct", "text": cleaned})

    # Trim trailing spaces
    while structured and structured[-1]["type"] == "space":
        structured.pop()

    text_out = "".join(out)
    text_out = re.sub(r"\s+", " ", text_out).strip()
    text_out = re.sub(r"\s+([.,!?;:])", r"\1", text_out)
    # Remove single trailing period to match clean IPA style (/ə briːf ... striːt/)
    if text_out.endswith(".") and text_out.count(".") == 1:
        text_out = text_out[:-1].strip()
        if structured and structured[-1]["type"] == "punct" and structured[-1]["text"] == ".":
            structured.pop()

    if not text_out:
        return "", [], word_count, missing

    return f"/{text_out}/", structured, word_count, missing


def text_to_ipa(text: str, accent: Accent = "en-US") -> Dict[str, object]:
    """Convert English sentence or paragraph text to IPA transcription."""
    lines = text.strip().splitlines()
    ipa_lines: List[str] = []
    token_lines: List[List[Dict[str, object]]] = []
    total_words = 0
    missing_words: List[str] = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            ipa_lines.append("")
            token_lines.append([])
            continue
        ipa_line, line_tokens, count, missing = _transcribe_line(stripped, accent)
        ipa_lines.append(ipa_line)
        token_lines.append(line_tokens)
        total_words += count
        for w in missing:
            if w not in missing_words:
                missing_words.append(w)

    return {
        "ipa": "\n".join(ipa_lines),
        "lines": token_lines,
        "word_count": total_words,
        "missing_words": missing_words,
    }
