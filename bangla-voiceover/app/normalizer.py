"""Deterministic Bangla text normalization for TTS.

Turns raw Bangla copy into a "pronunciation script": every number, symbol and
abbreviation is spelled out in words so the voice model never has to guess.
The output is meant to be shown to the user for editing before synthesis.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from .numbers import (
    MONTHS,
    decimal_to_words,
    digits_one_by_one,
    number_to_words,
    to_ascii_digits,
    year_to_words,
)

D = "[0-9০-৯]"
BN = "ঀ-৿"
NUM = rf"{D}+(?:,{D}+)*(?:\.{D}+)?"

# NFC turns the precomposed nukta letters (U+09DC, U+09DD, U+09DF) into
# consonant + nukta, so text pasted from PDFs and websites ends up in one form.
ZERO_WIDTH = dict.fromkeys(map(ord, "​‎‏﻿­"), None)

# Order matters: longer keys first (handled when the regex is built).
ABBREVIATIONS = {
    "বি.দ্র.": "বিশেষ দ্রষ্টব্য",
    "খ্রি.পূ.": "খ্রিস্টপূর্ব",
    "কি.মি.": "কিলোমিটার",
    "সে.মি.": "সেন্টিমিটার",
    "মি.মি.": "মিলিমিটার",
    "ডা.": "ডাক্তার", "ডাঃ": "ডাক্তার", "ডা:": "ডাক্তার",
    "মো.": "মোহাম্মদ", "মোঃ": "মোহাম্মদ", "মো:": "মোহাম্মদ",
    "মোসা.": "মোসাম্মৎ", "মোসাঃ": "মোসাম্মৎ", "মোছাঃ": "মোছাম্মৎ",
    "অধ্যা.": "অধ্যাপক", "প্রফে.": "প্রফেসর",
    "খ্রি.": "খ্রিস্টাব্দ", "খ্রিঃ": "খ্রিস্টাব্দ",
    "লি.": "লিমিটেড", "পৃ.": "পৃষ্ঠা", "নং": "নম্বর",
    "ড.": "ডক্টর",
    "Dr.": "ডক্টর", "Mr.": "মিস্টার", "Mrs.": "মিসেস", "Ms.": "মিস",
    "etc.": "ইত্যাদি", "vs.": "বনাম",
}

ORDINALS = {
    "১ম": "প্রথম", "২য়": "দ্বিতীয়", "৩য়": "তৃতীয়", "৪র্থ": "চতুর্থ",
    "৫ম": "পঞ্চম", "৬ষ্ঠ": "ষষ্ঠ", "৭ম": "সপ্তম", "৮ম": "অষ্টম",
    "৯ম": "নবম", "১০ম": "দশম",
    # Day-of-month forms used in dates: ১লা বৈশাখ, ২১শে ফেব্রুয়ারি
    "১লা": "পহেলা", "২রা": "দোসরা", "৩রা": "তেসরা", "৪ঠা": "চৌঠা",
}

UNITS_AFTER_NUMBER = {
    "km": "কিলোমিটার", "kg": "কেজি", "cm": "সেন্টিমিটার", "mm": "মিলিমিটার",
    "m": "মিটার", "g": "গ্রাম", "l": "লিটার", "ml": "মিলিলিটার",
}

CURRENCY_PREFIX = {"৳": "টাকা", "Tk": "টাকা", "BDT": "টাকা", "$": "ডলার", "€": "ইউরো", "£": "পাউন্ড", "₹": "রুপি"}

HOTLINE_WORDS = r"(?:হটলাইন|হেল্পলাইন|হেল্প লাইন|নম্বর|নাম্বার|নম্বরে|নাম্বারে|কল করুন|ফোন)"

URL_RE = re.compile(r"(?:https?://|www\.)\S+?(?=[.,!?)]*(?:\s|$))|[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


@dataclass
class Result:
    text: str
    warnings: list[str] = field(default_factory=list)


def _num(s: str) -> int:
    return int(to_ascii_digits(s).replace(",", ""))


def _words(s: str) -> str:
    return decimal_to_words(s) if "." in s else number_to_words(_num(s))


def clean_unicode(text: str) -> str:
    text = unicodedata.normalize("NFC", text).translate(ZERO_WIDTH)
    # A pipe or the Devanagari danda is often typed in place of the Bangla daari.
    text = text.replace("।", "।").replace(" | ", "। ").replace("|", "।")
    text = re.sub(r"[ \t ]+", " ", text)
    return text.strip()


def apply_lexicon(text: str, lexicon: dict[str, str] | None) -> str:
    for src in sorted(lexicon or {}, key=len, reverse=True):
        text = re.sub(rf"(?<![{BN}\w]){re.escape(src)}(?![{BN}\w])", lexicon[src], text)
    return text


def expand_abbreviations(text: str) -> str:
    keys = sorted(ABBREVIATIONS, key=len, reverse=True)
    pat = re.compile(rf"(?<![{BN}\w])(" + "|".join(map(re.escape, keys)) + ")")
    text = pat.sub(lambda m: ABBREVIATIONS[m.group(1)] + " ", text)
    # Chains of initials such as "এ.কে.এম." are read letter by letter.
    initials = re.compile(rf"(?<![{BN}])((?:[\u0985-\u09B9][\u0985-\u09B9\u09BE-\u09CD\u0981-\u0983]{{0,2}}\.){{2,}})")
    text = initials.sub(lambda m: " ".join(p for p in m.group(1).split(".") if p) + " ", text)
    return re.sub(r" {2,}", " ", text)


def expand_phone_numbers(text: str) -> str:
    def say(m: re.Match) -> str:
        raw = m.group(0)
        plus = "প্লাস " if raw.startswith("+") else ""
        return plus + digits_one_by_one(re.sub(r"[\s-]", "", raw))

    # Bangladeshi mobiles: 01XXXXXXXXX, optionally with +880 / 880 and separators.
    text = re.sub(rf"(?<!{D})(?:\+?(?:880|৮৮০)[\s-]?(?:0|০)?|0|০)(?:1|১){D}{{2,3}}[\s-]?{D}{{3}}[\s-]?{D}{{3,4}}(?!{D})", say, text)
    # Short hotlines after a cue word: "হটলাইন ৩৩৩", "হেল্পলাইন: ১৬২৬৩".
    text = re.sub(
        rf"({HOTLINE_WORDS}\s*[:：]?\s*)({D}{{3,6}})(?!{D})",
        lambda m: m.group(1) + digits_one_by_one(m.group(2)),
        text,
    )
    # Any other number with a leading zero (landlines, codes) is digit-by-digit.
    text = re.sub(rf"(?<![0-9০-৯.,])(?:0|০){D}{{4,}}(?![0-9০-৯.,])", say, text)
    return text


def expand_dates_and_times(text: str) -> str:
    def date(m: re.Match) -> str:
        d, mo, y = _num(m.group(1)), _num(m.group(2)), _num(m.group(3))
        if not (1 <= d <= 31 and 1 <= mo <= 12):
            return m.group(0)
        return f"{number_to_words(d)} {MONTHS[mo - 1]} {year_to_words(y)}"

    text = re.sub(rf"(?<!{D})({D}{{1,2}})[/.-]({D}{{1,2}})[/.-]({D}{{4}})(?!{D})", date, text)

    def time(m: re.Match) -> str:
        h, mi = _num(m.group(1)), _num(m.group(2))
        if h > 24 or mi > 59:
            return m.group(0)
        at = bool(m.group(3) and m.group(3).endswith("য়"))  # "১০:৩০টায়" = at 10:30
        if not mi:
            return number_to_words(h) + ("টায়" if at else "টা")
        return f"{number_to_words(h)}টা {number_to_words(mi)} মিনিট" + ("ে" if at else "")

    text = re.sub(rf"(?<!{D})({D}{{1,2}}):({D}{{2}})(?!{D})(\s*টায়?)?", time, text)
    text = re.sub(
        rf"(?<!{D})({D}{{4}})(?=\s*(?:সাল|খ্রিস্টাব্দ|খ্রি))",
        lambda m: year_to_words(_num(m.group(1))),
        text,
    )
    month_alt = "|".join(MONTHS)
    text = re.sub(
        rf"((?:{month_alt}),?\s+)({D}{{4}})(?!{D})",
        lambda m: m.group(1) + year_to_words(_num(m.group(2))),
        text,
    )
    return text


def expand_currency_and_percent(text: str) -> str:
    def money(amount: str, unit: str) -> str:
        a = to_ascii_digits(amount).replace(",", "")
        whole, _, frac = a.partition(".")
        out = f"{number_to_words(int(whole))} {unit}"
        if frac and unit == "টাকা" and int(frac):
            out += f" {number_to_words(int(frac.ljust(2, '0')[:2]))} পয়সা"
        elif frac and int(frac):
            out = f"{decimal_to_words(a)} {unit}"
        return out

    prefix = "|".join(map(re.escape, CURRENCY_PREFIX))
    text = re.sub(
        rf"({prefix})\.?\s*({NUM})",
        lambda m: money(m.group(2), CURRENCY_PREFIX[m.group(1)]),
        text,
    )
    text = re.sub(rf"({NUM})\s*(?:/-|৳)", lambda m: money(m.group(1), "টাকা"), text)
    text = re.sub(rf"({NUM})\s*টাকা", lambda m: money(m.group(1), "টাকা"), text)
    text = re.sub(rf"({NUM})\s*%", lambda m: _words(m.group(1)) + " শতাংশ", text)
    return text


def expand_numbers(text: str) -> str:
    for k, v in ORDINALS.items():
        text = re.sub(rf"(?<!{D}){re.escape(k)}", v, text)
    # "২১শে" -> "একুশে", "১৯শে" -> "উনিশে" (the word already ends in শ)
    text = re.sub(
        rf"(?<!{D})({D}{{1,2}})শে",
        lambda m: (w := number_to_words(_num(m.group(1)))) + ("ে" if w.endswith("শ") else "শে"),
        text,
    )
    text = re.sub(rf"(?<!{D})({D}+)(?:তম|তমো)", lambda m: number_to_words(_num(m.group(1))) + "তম", text)
    # Ranges: "১০-১২ জন" -> "দশ থেকে বারো জন"
    text = re.sub(
        rf"(?<![0-9০-৯.])({NUM})\s*[-–]\s*({NUM})(?!{D})",
        lambda m: f"{_words(m.group(1))} থেকে {_words(m.group(2))}",
        text,
    )
    units = "|".join(sorted(UNITS_AFTER_NUMBER, key=len, reverse=True))
    text = re.sub(
        rf"({NUM})\s*({units})(?![A-Za-z])",
        lambda m: f"{_words(m.group(1))} {UNITS_AFTER_NUMBER[m.group(2)]}",
        text,
    )
    # Numbers glued to a classifier stay glued: "৫টি" -> "পাঁচটি".
    return re.sub(NUM, lambda m: _words(m.group(0)), text)


def fix_sentence_punctuation(text: str) -> str:
    # A Latin full stop after Bangla text ends a sentence: use the daari.
    text = re.sub(rf"(?<=[{BN}])\s*\.(?!{D})(?=\s|$|[\"'”’)\]])", "।", text)
    text = re.sub(r"।\s*(?=\S)", "। ", text)
    text = re.sub(r"\s+([।,;?!])", r"\1", text)
    return re.sub(r" {2,}", " ", text).strip()


def normalize(text: str, lexicon: dict[str, str] | None = None) -> Result:
    warnings: list[str] = []
    text = clean_unicode(text)
    text = apply_lexicon(text, lexicon)

    protected: list[str] = []

    def protect(m: re.Match) -> str:
        protected.append(m.group(0))
        warnings.append(f"URL/email left as written: {m.group(0)}")
        return chr(0xE100 + len(protected) - 1)

    text = URL_RE.sub(protect, text)
    text = expand_abbreviations(text)
    text = expand_phone_numbers(text)
    text = expand_dates_and_times(text)
    text = expand_currency_and_percent(text)
    text = expand_numbers(text)
    text = fix_sentence_punctuation(text)
    text = re.sub("[\uE100-\uE8FF]", lambda m: protected[ord(m.group(0)) - 0xE100], text)

    latin = sorted(set(re.findall(r"\b[A-Za-z][A-Za-z'-]{1,}\b", URL_RE.sub("", text))))
    if latin:
        warnings.append(
            "English words kept as-is (add Bangla spellings to the lexicon if the voice "
            "mispronounces them): " + ", ".join(latin)
        )
    return Result(text=unicodedata.normalize("NFC", text), warnings=warnings)


def split_sentences(text: str, max_chars: int = 400) -> list[str]:
    """Split on ।?! and long-sentence commas so each TTS call stays short."""
    parts = re.split(r"(?<=[।?!.])\s+|\n+", text)
    out: list[str] = []
    for p in (p.strip() for p in parts):
        if not p:
            continue
        while len(p) > max_chars:
            cut = p.rfind(",", 0, max_chars)
            cut = cut if cut > 0 else p.rfind(" ", 0, max_chars)
            cut = cut if cut > 0 else max_chars
            out.append(p[: cut + 1].strip())
            p = p[cut + 1 :].strip()
        if p:
            out.append(p)
    return out


def chunk_script(text: str, max_chars: int) -> list[str]:
    """Pack whole sentences into chunks of up to max_chars, breaking at paragraphs.

    Fewer, longer requests keep the voice's tone and pace consistent.
    """
    chunks: list[str] = []
    for para in re.split(r"\n\s*\n", text):
        cur = ""
        for s in split_sentences(para, max_chars):
            if cur and len(cur) + 1 + len(s) > max_chars:
                chunks.append(cur)
                cur = s
            else:
                cur = f"{cur} {s}".strip()
        if cur:
            chunks.append(cur)
    return chunks
