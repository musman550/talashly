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
    # sawal asal mein angrezi ho (jawab ki zaban ki farmaish ke sath): chhota model Urdu/Hindi mein bakwas karta hai -> pehle SAHI angrezi jawab, phir 1 line khulasa
    if lang in ("roman", "ur", "hi") or re.search(r"[\u0900-\u097F]", text):
        if len(re.findall(r"\b(what|who|which|how|is|are|the|of|does|do|write|explain|difference|between|in|a|an)\b", text.lower())) >= 4:
            tgt = {"roman": "one short line in Roman Urdu (Latin letters)", "ur": "one short line in Urdu script"}.get(lang, "one short line in Hindi (Devanagari)")
            return f"\n\n(IMPORTANT: first give the correct, accurate answer in clear English, then add {tgt} summarizing it.)"
    # chhota seedha sawal Roman Urdu/Urdu/Hindi mein: model seedha us zaban mein ghalat tathya likhta hai ("rajdhani Punjab") -> pehle sawal angrezi mein samajh kar SAHI jawab, phir 1 line us zaban mein
    if len(text) <= 90 and not re.search(r"tafs?eel|detail|vistar|تفصیل|विस्तार|likh|لکھ|लिख", text, re.I) and (lang in ("roman", "ur") or re.search(r"[\u0900-\u097F]", text)):
        tgt = {"roman": "one short line in Roman Urdu (Latin letters)", "ur": "one short line in Urdu script"}.get(lang, "one short line in Hindi (Devanagari)")
        gl = " Glossary: rajdhani=capital city, shehar=city, mulk=country, kaun=who, kab=when, kahan=where, kitna=how much, kyun=why, kya=what, banao=make, batao=tell." if lang == "roman" else ""
        return f"\n\n(IMPORTANT: first translate the question into English, answer it correctly and factually in English (1-2 sentences), then add {tgt} with the same answer.{gl})"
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


_SHOT = {
    "roman": ("Internet kya hota hai? Thora tafseel se batao.",
              "Internet duniya bhar ke computers aur phones ka ek bara network hai jo aapas mein jude hote hain. Is ke zariye hum websites dekhte hain, "
              "messages bhejte hain aur videos chalate hain. Misaal ke taur par jab aap WhatsApp par message bhejte hain to wo internet se guzar kar "
              "doosre shakhs tak pahunchta hai."),
    "ur": ("انٹرنیٹ کیا ہے؟ تفصیل سے بتائیں۔",
           "انٹرنیٹ دنیا بھر کے کمپیوٹرز اور فونز کا ایک بڑا نیٹ ورک ہے جو ایک دوسرے سے جڑے ہوتے ہیں۔ اس کے ذریعے ہم ویب سائٹس دیکھتے، پیغام بھیجتے اور ویڈیوز چلاتے ہیں۔"),
    "hi": ("इंटरनेट क्या है? विस्तार से बताइए।",
           "इंटरनेट दुनिया भर के कंप्यूटरों और फोनों का एक बड़ा नेटवर्क है जो आपस में जुड़े होते हैं। इसके ज़रिए हम वेबसाइट देखते हैं, संदेश भेजते हैं और वीडियो चलाते हैं।"),
    "ar": ("ما هو الإنترنت؟ اشرح بالتفصيل.",
           "الإنترنت شبكة ضخمة تربط ملايين الحواسيب والهواتف حول العالم. عن طريقها نتصفح المواقع ونرسل الرسائل ونشاهد مقاطع الفيديو."),
}


def fewshot(text: str) -> list[dict]:
    """Chhota model sirf hidayat se zaban nahi pakadta (Roman Urdu -> Urdu script / English); ek chhota misali sawal-jawab behtar kaam karta hai."""
    lang = reply_lang(text)
    if lang not in _SHOT:
        if re.search(r"[\u0900-\u097F]", text):
            lang = "hi"
        elif re.search(r"[\u0600-\u06FF]", text):
            lang = "ar"
    shot = _SHOT.get(lang)
    return [{"role": "user", "content": shot[0]}, {"role": "assistant", "content": shot[1]}] if shot else []
