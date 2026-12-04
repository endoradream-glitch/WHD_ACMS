"""Bangla number-to-words, following Bangladeshi usage (হাজার / লাখ / কোটি)."""

BN_DIGITS = "০১২৩৪৫৬৭৮৯"
TO_ASCII = str.maketrans(BN_DIGITS, "0123456789")

# 0-99 are irregular in Bangla, so they are listed in full.
UNITS = (
    "শূন্য এক দুই তিন চার পাঁচ ছয় সাত আট নয় "
    "দশ এগারো বারো তেরো চৌদ্দ পনেরো ষোলো সতেরো আঠারো উনিশ "
    "বিশ একুশ বাইশ তেইশ চব্বিশ পঁচিশ ছাব্বিশ সাতাশ আটাশ ঊনত্রিশ "
    "ত্রিশ একত্রিশ বত্রিশ তেত্রিশ চৌত্রিশ পঁয়ত্রিশ ছত্রিশ সাঁইত্রিশ আটত্রিশ ঊনচল্লিশ "
    "চল্লিশ একচল্লিশ বিয়াল্লিশ তেতাল্লিশ চুয়াল্লিশ পঁয়তাল্লিশ ছেচল্লিশ সাতচল্লিশ আটচল্লিশ ঊনপঞ্চাশ "
    "পঞ্চাশ একান্ন বাহান্ন তিপ্পান্ন চুয়ান্ন পঞ্চান্ন ছাপ্পান্ন সাতান্ন আটান্ন ঊনষাট "
    "ষাট একষট্টি বাষট্টি তেষট্টি চৌষট্টি পঁয়ষট্টি ছেষট্টি সাতষট্টি আটষট্টি ঊনসত্তর "
    "সত্তর একাত্তর বাহাত্তর তিয়াত্তর চুয়াত্তর পঁচাত্তর ছিয়াত্তর সাতাত্তর আটাত্তর ঊনআশি "
    "আশি একাশি বিরাশি তিরাশি চুরাশি পঁচাশি ছিয়াশি সাতাশি আটাশি ঊননব্বই "
    "নব্বই একানব্বই বিরানব্বই তিরানব্বই চুরানব্বই পঁচানব্বই ছিয়ানব্বই সাতানব্বই আটানব্বই নিরানব্বই"
).split()
assert len(UNITS) == 100

DIGIT_WORDS = UNITS[:10]

MONTHS = [
    "জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে", "জুন",
    "জুলাই", "আগস্ট", "সেপ্টেম্বর", "অক্টোবর", "নভেম্বর", "ডিসেম্বর",
]


def to_ascii_digits(s: str) -> str:
    return s.translate(TO_ASCII)


def _below_thousand(n: int) -> str:
    hundreds, rest = divmod(n, 100)
    parts = []
    if hundreds:
        parts.append(UNITS[hundreds] + "শো")
    if rest:
        parts.append(UNITS[rest])
    return " ".join(parts)


def number_to_words(n: int) -> str:
    """12345678 -> 'এক কোটি তেইশ লাখ পঁয়তাল্লিশ হাজার ছয়শো আটাত্তর'."""
    if n == 0:
        return UNITS[0]
    if n < 0:
        return "ঋণাত্মক " + number_to_words(-n)
    crore, n = divmod(n, 10_000_000)
    lakh, n = divmod(n, 100_000)
    thousand, n = divmod(n, 1000)
    parts = []
    if crore:
        parts.append(number_to_words(crore) + " কোটি")
    if lakh:
        parts.append(UNITS[lakh] + " লাখ")
    if thousand:
        parts.append(UNITS[thousand] + " হাজার")
    if n:
        parts.append(_below_thousand(n))
    return " ".join(parts)


def year_to_words(y: int) -> str:
    """1971 -> 'উনিশশো একাত্তর'; 2025 -> 'দুই হাজার পঁচিশ' (Bangladeshi broadcast usage)."""
    if 1100 <= y <= 1999:
        hi, lo = divmod(y, 100)
        return UNITS[hi] + "শো" + (" " + UNITS[lo] if lo else "")
    return number_to_words(y)


def digits_one_by_one(s: str) -> str:
    return " ".join(DIGIT_WORDS[int(c)] for c in to_ascii_digits(s) if c.isdigit())


def decimal_to_words(s: str) -> str:
    """'3.25' -> 'তিন দশমিক দুই পাঁচ'."""
    s = to_ascii_digits(s).replace(",", "")
    whole, _, frac = s.partition(".")
    out = number_to_words(int(whole or 0))
    if frac:
        out += " দশমিক " + digits_one_by_one(frac)
    return out
