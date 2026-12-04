import pytest

from app.normalizer import chunk_script, normalize, split_sentences
from app.numbers import number_to_words, year_to_words


def n(text, **kw):
    return normalize(text, **kw).text


@pytest.mark.parametrize(
    "value, words",
    [
        (0, "শূন্য"),
        (7, "সাত"),
        (45, "পঁয়তাল্লিশ"),
        (99, "নিরানব্বই"),
        (100, "একশো"),
        (250, "দুইশো পঞ্চাশ"),
        (1000, "এক হাজার"),
        (2025, "দুই হাজার পঁচিশ"),
        (100000, "এক লাখ"),
        (1550000, "পনেরো লাখ পঞ্চাশ হাজার"),
        (12345678, "এক কোটি তেইশ লাখ পঁয়তাল্লিশ হাজার ছয়শো আটাত্তর"),
        (1000000000, "একশো কোটি"),
    ],
)
def test_number_to_words(value, words):
    assert number_to_words(value) == words


def test_year_style():
    assert year_to_words(1971) == "উনিশশো একাত্তর"
    assert year_to_words(1900) == "উনিশশো"
    assert year_to_words(2024) == "দুই হাজার চব্বিশ"


def test_bengali_and_arabic_digits():
    assert n("আমার ৩টি বই আছে।") == "আমার তিনটি বই আছে।"
    assert n("আমার 3টি বই আছে।") == "আমার তিনটি বই আছে।"


def test_comma_grouped_numbers():
    assert n("১,২৫,০০০ মানুষ") == "এক লাখ পঁচিশ হাজার মানুষ"
    assert n("125,000 মানুষ") == "এক লাখ পঁচিশ হাজার মানুষ"


def test_decimal():
    assert n("প্রবৃদ্ধি ৬.৫ হয়েছে") == "প্রবৃদ্ধি ছয় দশমিক পাঁচ হয়েছে"


def test_currency():
    assert n("দাম ৳৫০০") == "দাম পাঁচশো টাকা"
    assert n("দাম ৫০০ টাকা") == "দাম পাঁচশো টাকা"
    assert n("দাম Tk. 1,200") == "দাম এক হাজার দুইশো টাকা"
    assert n("দাম ৳১২.৫০") == "দাম বারো টাকা পঞ্চাশ পয়সা"
    assert n("মূল্য ২৫০/-") == "মূল্য দুইশো পঞ্চাশ টাকা"
    assert n("দাম $20") == "দাম বিশ ডলার"


def test_percent():
    assert n("২৫% ছাড়") == "পঁচিশ শতাংশ ছাড়"
    assert n("৩.৫% সুদ") == "তিন দশমিক পাঁচ শতাংশ সুদ"


def test_mobile_number_digit_by_digit():
    assert n("কল করুন ০১৭১২৩৪৫৬৭৮") == "কল করুন শূন্য এক সাত এক দুই তিন চার পাঁচ ছয় সাত আট"
    assert n("+৮৮০১৭১২৩৪৫৬৭৮").startswith("প্লাস আট আট শূন্য এক সাত")
    assert n("01712-345678") == "শূন্য এক সাত এক দুই তিন চার পাঁচ ছয় সাত আট"


def test_hotline_digit_by_digit():
    assert n("হটলাইন ৩৩৩ নম্বরে") == "হটলাইন তিন তিন তিন নম্বরে"
    assert n("হেল্পলাইন: ১৬২৬৩") == "হেল্পলাইন: এক ছয় দুই ছয় তিন"


def test_date_time_year():
    assert n("১৬/১২/১৯৭১ তারিখে") == "ষোলো ডিসেম্বর উনিশশো একাত্তর তারিখে"
    assert n("১৯৭১ সালে স্বাধীন") == "উনিশশো একাত্তর সালে স্বাধীন"
    assert n("সকাল ১০:৩০ টায়") == "সকাল দশটা ত্রিশ মিনিটে"
    assert n("রাত ৯:০০টায়") == "রাত নয়টায়"
    assert n("সকাল ১০:৩০") == "সকাল দশটা ত্রিশ মিনিট"
    assert n("রাত ৯:০০") == "রাত নয়টা"


def test_ordinals_and_ranges():
    assert n("১ম স্থান") == "প্রথম স্থান"
    assert n("২১তম জন্মদিন") == "একুশতম জন্মদিন"
    assert n("১০-১২ জন") == "দশ থেকে বারো জন"
    assert n("১লা বৈশাখ") == "পহেলা বৈশাখ"
    assert n("২১শে ফেব্রুয়ারি") == "একুশে ফেব্রুয়ারি"
    assert n("৫ই মে") == "পাঁচই মে"


def test_units():
    assert n("৫ km পথ") == "পাঁচ কিলোমিটার পথ"


def test_abbreviations():
    assert n("ডা. রহিম") == "ডাক্তার রহিম"
    assert n("মোঃ করিম") == "মোহাম্মদ করিম"
    assert n("বি.দ্র. সময়মতো আসুন") == "বিশেষ দ্রষ্টব্য সময়মতো আসুন"
    assert n("এ.কে.এম. ফজলুল") == "এ কে এম ফজলুল"


def test_latin_period_becomes_daari():
    assert n("আমি ভাত খাই. সে পড়ে.") == "আমি ভাত খাই। সে পড়ে।"


def test_decimals_and_urls_keep_their_dots():
    r = normalize("দেখুন www.example.com. দাম ৩.৫ শতাংশ বেড়েছে.")
    assert "www.example.com" in r.text
    assert "তিন দশমিক পাঁচ" in r.text
    assert r.text.endswith("বেড়েছে।")
    assert any("URL" in w for w in r.warnings)


def test_unicode_cleanup():
    decomposed = "য়"  # য + nukta
    assert n("সম" + decomposed) == "সময়"
    assert n("কথা​ বল") == "কথা বল"
    assert n("ভালো | খুব") == "ভালো। খুব"


def test_lexicon_overrides():
    assert n("Google ব্যবহার করুন", lexicon={"Google": "গুগল"}) == "গুগল ব্যবহার করুন"


def test_english_words_are_flagged():
    r = normalize("আমাদের Facebook পেজে লাইক দিন।")
    assert any("Facebook" in w for w in r.warnings)


def test_split_sentences():
    parts = split_sentences("প্রথম বাক্য। দ্বিতীয় বাক্য? তৃতীয়!")
    assert parts == ["প্রথম বাক্য।", "দ্বিতীয় বাক্য?", "তৃতীয়!"]
    long = "শব্দ, " * 200
    assert all(len(p) <= 401 for p in split_sentences(long))


def test_chunk_script_packs_sentences():
    text = "ক। খ। গ।\n\nঘ।"
    assert chunk_script(text, 100) == ["ক। খ। গ।", "ঘ।"]
    assert chunk_script(text, 5) == ["ক। খ।", "গ।", "ঘ।"]
