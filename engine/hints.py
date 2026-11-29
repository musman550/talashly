"""Chhote, sahi hints jo model ko galat library/zaban se bachate hain (model 1.7B/4B hai, isay yaad dilana parta hai)."""
from __future__ import annotations

import re

from .lang import reply_lang

LIBS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"you ?tube|\byt\b", re.I), "YouTube download: use the real library yt-dlp (pip install yt-dlp), never pytube or a library named 'py'."),
    (re.compile(r"video|reel|shorts?|clip|ffmpeg", re.I), "Video editing: call ffmpeg via subprocess (ffmpeg binary from imageio-ffmpeg) or use moviepy; never invent library names."),
    (re.compile(r"scrap|crawl", re.I), "Scraping: requests + beautifulsoup4 (bs4); respect robots.txt and add a delay."),
    (re.compile(r"telegram", re.I), "Telegram bot: python-telegram-bot (v20+, async) or aiogram."),
    (re.compile(r"discord", re.I), "Discord bot: discord.py."),
    (re.compile(r"\bexcel\b|xlsx", re.I), "Excel: openpyxl or pandas."),
    (re.compile(r"\bpdf\b", re.I), "PDF: pypdf for reading, reportlab for creating."),
    (re.compile(r"\bapi\b|server|backend", re.I), "Web API in Python: FastAPI or Flask."),
]


def lib_hints(text: str) -> str:
    out = [h for rx, h in LIBS if rx.search(text)][:3]
    return (" Library facts (follow them): " + " ".join(out)) if out else ""


_FR_ES_DE = re.compile(r"\b(le|la|les|des|une|est|pour|dans|el|los|las|una|para|con|der|die|das|und|nicht|ein|eine|mit|ist)\b", re.I)


def lang_note(text: str) -> str:
    lang = reply_lang(text)
    nonascii = sum(ord(c) > 127 for c in text)
    if lang == "roman":
        return (" The user writes Roman Urdu (Urdu in Latin letters, mixed with English words). Understand it as Urdu, "
                "reply in simple Roman Urdu, keep technical terms and code in English. If you truly cannot understand, ask one short question in Roman Urdu; never invent an answer.")
    if lang == "ur":
        return " The user writes Urdu: reply in simple Urdu script, keep code and technical terms in English."
    if nonascii > max(3, len(text) * .25) or len(_FR_ES_DE.findall(text)) >= 3:
        return " Reply in exactly the same language and script as the user's message, even for technical terms; never switch to English."
    return ""


def extra(text: str) -> str:
    """System prompt ke aakhir mein jodne ka tukra."""
    return lang_note(text) + lib_hints(text)


_SCRIPTS = [(re.compile(r"[\u0900-\u097F]"), "Hindi (Devanagari script)"), (re.compile(r"[\u0400-\u04FF]"), "Russian"),
            (re.compile(r"[\u3040-\u30FF\u4E00-\u9FFF]"), "the same language as the question (Japanese/Chinese)"),
            (re.compile(r"[\uAC00-\uD7AF]"), "Korean")]
_LATIN = {"French": re.compile(r"\b(le|la|les|des|une|est|pour|dans|que|en d\u00e9tail)\b", re.I),
          "Spanish": re.compile(r"\b(el|los|las|una|para|con|es|en detalle)\b", re.I),
          "German": re.compile(r"\b(der|die|das|und|nicht|ein|eine|mit|ist|ausf\u00fchrlich)\b", re.I)}


def reply_tag(text: str) -> str:
    """Chhota model system prompt ki zaban-hidayat bhool jata hai; sawal ke sath hi yaad dilao (user message ke aakhir mein)."""
    lang = reply_lang(text)
    name = {"roman": "Roman Urdu (Urdu written in Latin letters, technical terms in English)", "ur": "Urdu (Urdu script)"}.get(lang, "")
    if not name:
        if re.search(r"[\u0600-\u06FF]", text):
            name = "Arabic"
        else:
            name = next((n for rx, n in _SCRIPTS if rx.search(text)), "")
        if not name:
            best = max(_LATIN.items(), key=lambda kv: len(kv[1].findall(text)))
            name = best[0] if len(best[1].findall(text)) >= 3 else ""
    return f"\n\n(IMPORTANT: write your whole answer in {name}.)" if name else ""
