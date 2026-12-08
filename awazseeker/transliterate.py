"""Rule-based transliteration of Urdu, Hindi and Punjabi script text
into Roman script, using only the Python standard library.

Honest scope: this is a deterministic mapping-table engine plus a
common-word dictionary. Urdu and Hindi are normally written without
short vowels, so letter-by-letter mapping alone produces consonant
skeletons; the dictionary carries the high-frequency words exactly,
and a vowel-insertion rule keeps unknown words readable. Ambiguous
words can still need a human glance — see README "Known limits".
"""

import re
import unicodedata

# ---------------------------------------------------------------- digits

_DIGIT_MAP = {}
for _i in range(10):
    _DIGIT_MAP[chr(0x0660 + _i)] = str(_i)   # Arabic-Indic
    _DIGIT_MAP[chr(0x06F0 + _i)] = str(_i)   # Extended Arabic-Indic (Urdu)
    _DIGIT_MAP[chr(0x0966 + _i)] = str(_i)   # Devanagari
    _DIGIT_MAP[chr(0x0A66 + _i)] = str(_i)   # Gurmukhi

_PUNCT_MAP = {
    "؟": "?",   # Urdu question mark
    "،": ",",   # Urdu comma
    "۔": ".",   # Urdu full stop
    "؛": ";",   # Urdu semicolon
    "।": ".",   # Devanagari danda
    "॥": ".",
}

_VOWELS = set("aeiou")


def _map_digits_punct(text):
    out = []
    for ch in text:
        if ch in _DIGIT_MAP:
            out.append(_DIGIT_MAP[ch])
        elif ch in _PUNCT_MAP:
            out.append(_PUNCT_MAP[ch])
        else:
            out.append(ch)
    return "".join(out)


# ---------------------------------------------------------------- Urdu

_URDU_NORMALIZE = {
    "ي": "ی",  # Arabic yeh -> Urdu yeh
    "ى": "ی",  # alef maksura -> Urdu yeh
    "ك": "ک",  # Arabic kaf -> Urdu kaf
    "ة": "ہ",  # teh marbuta -> heh goal (final 'a' rule applies)
    "ـ": "",   # tatweel
    "ٱ": "ا",
    "ٰ": "ا",  # superscript alef
}

_URDU_DIACRITICS = set("ًٌٍَُِّْٓٔ")  # tanween, zabar, pesh, zair, shadda handled separately
_SHADDA = "ّ"

_URDU_LETTERS = {
    "ا": "a", "آ": "aa", "ب": "b", "پ": "p", "ت": "t", "ٹ": "t",
    "ث": "s", "ج": "j", "چ": "ch", "ح": "h", "خ": "kh", "د": "d",
    "ڈ": "d", "ذ": "z", "ر": "r", "ڑ": "r", "ز": "z", "ژ": "zh",
    "س": "s", "ش": "sh", "ص": "s", "ض": "z", "ط": "t", "ظ": "z",
    "غ": "gh", "ف": "f", "ق": "q", "ک": "k", "گ": "g", "ل": "l",
    "م": "m", "ن": "n", "ں": "n", "ؤ": "o", "ئ": "i", "ے": "e",
    "ء": "", "ؤ": "o",
}

_URDU_ASPIRATE = {"b", "p", "t", "j", "ch", "d", "k", "g", "r"}

# Common-word dictionary: exact Roman Urdu for high-frequency words
# whose spelling cannot be derived letter by letter.
URDU_WORDS = {
    "ہے": "hai", "ہیں": "hain", "ہو": "ho", "ہوں": "hoon", "ہوگا": "hoga",
    "ہوگی": "hogi", "ہونگے": "hongay", "ہوا": "hua", "ہوئی": "hui",
    "ہوئے": "hue", "تھا": "tha", "تھی": "thi", "تھے": "thay",
    "میں": "mein", "میںنے": "mein ne", "ہم": "hum", "تم": "tum",
    "آپ": "aap", "یہ": "yeh", "وہ": "woh", "یہی": "yahi", "وہی": "wohi",
    "کا": "ka", "کی": "ki", "کے": "ke", "کو": "ko", "سے": "se",
    "پر": "par", "نے": "ne", "اور": "aur", "یا": "ya", "بھی": "bhi",
    "نہیں": "nahin", "نہ": "na", "کیا": "kya", "کیوں": "kyun",
    "کب": "kab", "کہاں": "kahan", "کیسے": "kaise", "کون": "kaun",
    "کتنا": "kitna", "کتنی": "kitni", "کتنے": "kitne", "کہ": "keh",
    "اگر": "agar", "مگر": "magar", "لیکن": "lekin", "تو": "to",
    "بہت": "bohat", "بہترین": "behtareen", "اچھا": "acha",
    "اچھی": "achi", "اچھے": "achay", "برا": "bura", "بڑا": "bara",
    "بڑی": "bari", "بڑے": "baray", "چھوٹا": "chhota", "چھوٹی": "chhoti",
    "نیا": "naya", "نئی": "nai", "پرانا": "purana", "پرانی": "purani",
    "ایک": "ek", "دو": "do", "تین": "teen", "چار": "chaar",
    "پانچ": "paanch", "چھ": "chhe", "سات": "saat", "آٹھ": "aath",
    "نو": "nau", "دس": "das", "سو": "sau", "ہزار": "hazaar",
    "میرا": "mera", "میری": "meri", "میرے": "mere", "تیرا": "tera",
    "تیری": "teri", "ہمارا": "hamara", "ہماری": "hamari",
    "تمہارا": "tumhara", "آپکا": "aapka", "آپکی": "aapki",
    "اس": "is", "اسکا": "iska", "اسکی": "iski", "اسکے": "iske",
    "اسے": "ise", "ان": "un", "انکا": "unka", "انکی": "unki",
    "انہیں": "unhein", "مجھے": "mujhe", "تجھے": "tujhe",
    "ہمیں": "humein", "تمہیں": "tumhein", "آپکو": "aapko",
    "کرنا": "karna", "کرتا": "karta", "کرتی": "karti", "کرتے": "karte",
    "کرو": "karo", "کریں": "karein", "کر": "kar", "کیاگیا": "kiya gaya",
    "دیکھنا": "dekhna", "دیکھو": "dekho", "دیکھیں": "dekhein",
    "سننا": "sunna", "سنو": "suno", "کہنا": "kehna", "کہو": "kaho",
    "جانا": "jana", "جاؤ": "jao", "آنا": "aana", "آؤ": "aao",
    "رہنا": "rehna", "رہا": "raha", "رہی": "rahi", "رہے": "rahe",
    "چاہیے": "chahiye", "چاہتا": "chahta", "چاہتی": "chahti",
    "چاہتے": "chahte", "سکتا": "sakta", "سکتی": "sakti",
    "سکتے": "sakte", "لینا": "lena", "دینا": "dena", "لو": "lo",
    "دو": "do", "ملنا": "milna", "ملا": "mila", "ملی": "mili",
    "وقت": "waqt", "آج": "aaj", "کل": "kal", "اب": "ab",
    "پھر": "phir", "پہلے": "pehle", "بعد": "baad", "ساتھ": "saath",
    "بغیر": "baghair", "لیے": "liye", "بارے": "bare", "طرح": "tarah",
    "جیسے": "jaise", "ایسے": "aise", "ویسے": "waise", "اتنا": "itna",
    "اتنی": "itni", "جتنا": "jitna", "سب": "sab", "سبھی": "sabhi",
    "ہر": "har", "کچھ": "kuchh", "کوئی": "koi", "کبھی": "kabhi",
    "ہمیشہ": "hamesha", "ابھی": "abhi", "جلدی": "jaldi",
    "دھیرے": "dheere", "آہستہ": "aahista", "تیز": "tez",
    "زندگی": "zindagi", "دنیا": "dunya", "لوگ": "log", "آدمی": "aadmi",
    "عورت": "aurat", "بچہ": "bachcha", "بچے": "bachche",
    "لڑکا": "larka", "لڑکی": "larki", "لڑکے": "larke",
    "دوست": "dost", "گھر": "ghar", "شہر": "sheher", "ملک": "mulk",
    "پاکستان": "Pakistan", "لاہور": "Lahore", "کراچی": "Karachi",
    "کتاب": "kitab", "مدرسہ": "madrasa", "اسکول": "school",
    "کام": "kaam", "پیسہ": "paisa", "پیسے": "paisay", "کھانا": "khana",
    "پانی": "pani", "چائے": "chai", "محبت": "mohabbat",
    "خوب": "khoob", "خوبصورت": "khoobsurat", "زبردست": "zabardast",
    "شکریہ": "shukriya", "مہربانی": "meherbani", "السلام": "Assalam",
    "وعلیکم": "Waalaikum", "علیکم": "Alaikum", "اللہ": "Allah", "خدا": "Khuda",
    "بنائیں": "banayen", "بناؤں": "banaun", "گے": "ge", "گی": "gi",
    "ملتی": "milti", "ملتا": "milta", "ملتے": "milte", "پاس": "paas",
    "کتابیں": "kitabein", "کتابوں": "kitabon", "باتوں": "baaton",
    "لوگوں": "logon", "دوستوں": "doston", "بچوں": "bachchon",
    "لڑکوں": "larkon", "عورتوں": "auraton", "آدمیوں": "aadmiyon",
    "کاموں": "kaamon", "دنوں": "dinon", "راتوں": "raaton",
    "سالوں": "saalon", "شہروں": "shehron", "گھروں": "gharon",
    "راستوں": "raston", "باتیں": "baatein", "کہانیاں": "kahaniyan",
    "ویڈیوز": "videos", "دیکھیں": "dekhein", "سنیں": "sunein",
    "پڑھیں": "parhein", "لکھیں": "likhein", "سمجھیں": "samjhein",
    "سمجھ": "samajh", "سمجھا": "samjha", "سمجھی": "samjhi",
    "پڑھنا": "parhna", "لکھنا": "likhna", "کھیلنا": "khelna",
    "کھیلتا": "khelta", "کھیلتی": "khelti", "دیکھتا": "dekhta",
    "دیکھتی": "dekhti", "دیکھتے": "dekhte", "سنتا": "sunta",
    "سنتی": "sunti", "کہتا": "kehta", "کہتی": "kehti",
    "کہتے": "kehte", "جاتا": "jata", "جاتی": "jati", "جاتے": "jate",
    "آتا": "aata", "آتی": "aati", "آتے": "aate", "رہتا": "rehta",
    "رہتی": "rehti", "رہتے": "rehte", "ہوتا": "hota", "ہوتی": "hoti",
    "ہوتے": "hote", "رکھنا": "rakhna", "رکھتا": "rakhta",
    "رکھتی": "rakhti", "رکھو": "rakho", "رکھیں": "rakhein",
    "لگتا": "lagta", "لگتی": "lagti", "لگتے": "lagte",
    "بننا": "banna", "بنتا": "banta", "بنایا": "banaya",
    "بنائی": "banai", "بنائے": "banaye", "چلنا": "chalna",
    "چلتا": "chalta", "چلتی": "chalti", "چلو": "chalo",
    "بیٹھنا": "baithna", "بیٹھو": "baitho", "کھڑا": "khara",
    "کھڑی": "khari", "کھڑے": "kharay", "سونا": "sona",
    "سوتا": "sota", "سوتی": "soti", "جاگنا": "jagna",
    "جاگتا": "jagta", "جاگتی": "jagti", "کھاتا": "khata",
    "کھاتی": "khati", "کھاتے": "khate", "پیتا": "peeta",
    "پیتی": "peeti", "پیتے": "peete", "ہنستا": "hansta",
    "ہنستی": "hansti", "روتا": "rota", "روتی": "roti",
    "بولنا": "bolna", "بولتا": "bolta", "بولتی": "bolti",
    "بولو": "bolo", "بولیں": "bolein", "بتانا": "batana",
    "بتاؤ": "batao", "بتائیں": "batayen", "بتایا": "bataya",
    "بتائی": "batai", "دکھانا": "dikhana", "دکھاؤ": "dikhao",
    "سکھانا": "sikhana", "سیکھنا": "seekhna", "سیکھا": "seekha",
    "روز": "roz", "پڑھتا": "parhta", "پڑھتی": "parhti",
    "پڑھتے": "parhte", "پڑھا": "parha", "پڑھی": "parhi",
    "یاد": "yaad", "یادیں": "yaadein", "یادوں": "yaadon",
    "سیکھیں": "seekhein", "سکھاؤ": "sikhao",
    "نام": "naam", "بات": "baat", "باتیں": "baatein", "خبر": "khabar",
    "سوال": "sawal", "جواب": "jawab", "مسئلہ": "masla",
    "مشکل": "mushkil", "آسان": "aasaan", "سچ": "sach", "جھوٹ": "jhoot",
    "ٹھیک": "theek", "غلط": "ghalat", "صحیح": "sahih",
    "علم": "ilm", "عید": "Eid", "شروع": "shuru", "ختم": "khatam",
    "پہلا": "pehla", "دوسرا": "dusra", "تیسرا": "teesra",
    "آخری": "aakhri", "نیا": "naya", "پرانا": "purana",
    "گرم": "garam", "ٹھنڈا": "thanda", "لمبا": "lamba",
    "اونچا": "ooncha", "نیچا": "neecha", "قریب": "qareeb",
    "دور": "door", "اندر": "andar", "باہر": "bahar",
    "اوپر": "oopar", "نیچے": "neeche", "سامنے": "saamne",
    "پیچھے": "peechhe", "درمیان": "darmiyan", "طرف": "taraf",
    "ویڈیو": "video", "موبائل": "mobile", "انٹرنیٹ": "internet",
    "کمپیوٹر": "computer", "چینل": "channel", "سبسکرائب": "subscribe",
    "لائک": "like", "شیئر": "share", "کمنٹ": "comment",
    "دوستو": "dosto", "بھائی": "bhai", "بہن": "behen",
    "امی": "ami", "ابو": "abu", "ماں": "maan", "باپ": "baap",
    "بیٹا": "beta", "بیٹی": "beti", "شادی": "shadi",
    "نوکری": "naukri", "کاروبار": "karobar", "محنت": "mehnat",
    "کامیابی": "kamyabi", "کامیاب": "kamyab", "ناکامی": "nakami",
    "امید": "umeed", "خواب": "khwab", "دل": "dil", "آنکھ": "aankh",
    "ہاتھ": "haath", "سر": "sar", "منہ": "munh", "زبان": "zuban",
    "اردو": "Urdu", "انگریزی": "Angrezi", "ہندی": "Hindi",
    "پنجابی": "Punjabi", "زبان": "zuban", "لفظ": "lafz",
    "جملہ": "jumla", "کہانی": "kahani", "نظم": "nazm",
    "غزل": "ghazal", "شعر": "sher", "گانا": "gana", "موسیقی": "moseeqi",
    "فلم": "film", "کھیل": "khel", "کرکٹ": "cricket",
    "جیت": "jeet", "ہار": "haar", "میچ": "match", "ٹیم": "team",
    "کھلاڑی": "khiladi", "موسم": "mausam", "بارش": "barish",
    "دھوپ": "dhoop", "ہوا": "hawa", "بادل": "badal",
    "سورج": "suraj", "چاند": "chand", "ستارہ": "sitara",
    "زمین": "zameen", "آسمان": "aasmaan", "سمندر": "samandar",
    "دریا": "darya", "پہاڑ": "pahar", "جنگل": "jangal",
    "راستہ": "rasta", "سڑک": "sarak", "بازار": "bazar",
    "دکان": "dukan", "مسجد": "masjid", "عبادت": "ibadat",
    "دعا": "dua", "نماز": "namaz", "روزہ": "roza",
    "صحت": "sehat", "بیمار": "beemar", "ڈاکٹر": "doctor",
    "دوا": "dawa", "علاج": "ilaj", "تھک": "thak", "نیند": "neend",
    "جاگ": "jaag", "صبح": "subah", "شام": "sham", "رات": "raat",
    "دن": "din", "ہفتہ": "hafta", "مہینہ": "mahina", "سال": "saal",
    "پچھلا": "pichhla", "اگلا": "agla", "موجودہ": "maujooda",
    "خاص": "khaas", "عام": "aam", "اہم": "aham", "ضروری": "zaroori",
    "ممکن": "mumkin", "ناممکن": "namumkin", "یقین": "yaqeen",
    "شاید": "shayad", "ضرور": "zaroor", "بالکل": "bilkul",
    "تقریباً": "taqreeban", "خاصطور": "khaas taur",
}


def _urdu_normalize_word(word):
    out = []
    for ch in word:
        ch = _URDU_NORMALIZE.get(ch, ch)
        if ch == "":
            continue
        out.append(ch)
    return "".join(out)


def _urdu_strip_diacritics(word):
    return "".join(ch for ch in word if ch not in _URDU_DIACRITICS)


def _urdu_letter_pass(word):
    """Letter-by-letter mapping with context rules. Returns (roman, unmapped)."""
    units = []
    unmapped = 0
    n = len(word)
    for i, ch in enumerate(word):
        if ch in _DIGIT_MAP:
            units.append(_DIGIT_MAP[ch])
            continue
        if ch == _SHADDA:
            # double the previous consonant unit
            if units and units[-1] not in _VOWELS and units[-1] not in ("aa", "ee", "oo"):
                units.append(units[-1][-1])
            continue
        if ch in _URDU_DIACRITICS:
            continue
        if ch == "ھ":  # do-chashmi he: aspiration
            if units and units[-1] in _URDU_ASPIRATE:
                units[-1] = units[-1] + "h"
            else:
                units.append("h")
            continue
        if ch == "و":
            units.append("w" if i == 0 else "o")
            continue
        if ch == "ی":
            units.append("y" if i == 0 else "i")
            continue
        if ch == "ع":
            units.append("a" if i == 0 else "")
            continue
        if ch == "ہ":
            units.append("a" if i == n - 1 and n > 1 else "h")
            continue
        if ch in _URDU_LETTERS:
            units.append(_URDU_LETTERS[ch])
            continue
        if "\u0600" <= ch <= "\u06ff":
            unmapped += 1
            continue
        units.append(ch)
    return units, unmapped


def _insert_vowels(units):
    """Insert 'a' between consonant units where Urdu omitted the vowel.

    A pair gets an inserted vowel when it starts the word or when a
    vowel exists later in the word; word-final clusters (dost, waqt's
    -qt) are left alone.
    """
    units = [u for u in units if u != ""]
    if not units:
        return ""

    def is_vowel(u):
        return u in _VOWELS or u in ("aa", "ee", "oo", "ai", "au")

    out = []
    for i, u in enumerate(units):
        out.append(u)
        if i + 1 < len(units) and not is_vowel(u) and not is_vowel(units[i + 1]):
            later_vowel = any(is_vowel(x) for x in units[i + 2:])
            if i == 0 or later_vowel:
                out.append("a")
    return "".join(out)


def _transliterate_urdu_word(word):
    norm = _urdu_normalize_word(word)
    bare = _urdu_strip_diacritics(norm)
    if bare in URDU_WORDS:
        return URDU_WORDS[bare], 0
    units, unmapped = _urdu_letter_pass(norm)
    return _insert_vowels(units), unmapped


# ---------------------------------------------------------------- Devanagari

_DEVA_VOWELS = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo",
    "ऋ": "ri", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au",
    "ऑ": "o", "ऎ": "e", "ऍ": "e",
}
_DEVA_MATRAS = {
    "ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo", "ृ": "ri",
    "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ॉ": "o", "ॅ": "e", "ॆ": "e",
}
_DEVA_CONS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ng",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "ny",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v", "श": "sh",
    "ष": "sh", "स": "s", "ह": "h",
    "क़": "q", "ख़": "kh", "ग़": "gh", "ज़": "z", "ड़": "r",
    "ढ़": "rh", "फ़": "f", "य़": "y",
}
_DEVA_NUKTA_BASE = {"क": "q", "ख": "kh", "ग": "gh", "ज": "z",
                    "ड": "r", "ढ": "rh", "फ": "f", "य": "y"}
_DEVA_VIRAMA = "्"
_DEVA_NUKTA = "़"
_DEVA_SIGNS = {"ं": "n", "ँ": "n", "ः": "h", "ऽ": ""}

HINDI_WORDS = {
    "है": "hai", "हैं": "hain", "हो": "ho", "हूँ": "hoon", "हूं": "hoon",
    "था": "tha", "थी": "thi", "थे": "thay", "होगा": "hoga",
    "होगी": "hogi", "होंगे": "hongay", "मैं": "main", "हम": "hum",
    "तुम": "tum", "आप": "aap", "यह": "yeh", "वह": "woh",
    "ये": "ye", "वे": "ve", "का": "ka", "की": "ki", "के": "ke",
    "को": "ko", "से": "se", "पर": "par", "ने": "ne", "और": "aur",
    "या": "ya", "भी": "bhi", "नहीं": "nahin", "न": "na",
    "क्या": "kya", "क्यों": "kyun", "कब": "kab", "कहाँ": "kahan",
    "कैसे": "kaise", "कौन": "kaun", "कितना": "kitna",
    "कितनी": "kitni", "कितने": "kitne", "अगर": "agar", "मगर": "magar",
    "लेकिन": "lekin", "तो": "to", "बहुत": "bohat", "अच्छा": "acha",
    "अच्छी": "achi", "अच्छे": "achay", "बड़ा": "bara", "बड़ी": "bari",
    "बड़े": "baray", "छोटा": "chhota", "छोटी": "chhoti",
    "नया": "naya", "नई": "nai", "पुराना": "purana", "एक": "ek",
    "दो": "do", "तीन": "teen", "चार": "chaar", "पाँच": "paanch",
    "पांच": "paanch", "छह": "chhe", "सात": "saat", "आठ": "aath",
    "नौ": "nau", "दस": "das", "मेरा": "mera", "मेरी": "meri",
    "मेरे": "mere", "तेरा": "tera", "तेरी": "teri", "हमारा": "hamara",
    "हमारी": "hamari", "तुम्हारा": "tumhara", "आपका": "aapka",
    "आपकी": "aapki", "इस": "is", "इसका": "iska", "इसकी": "iski",
    "उस": "us", "उसका": "uska", "उसकी": "uski", "मुझे": "mujhe",
    "तुझे": "tujhe", "हमें": "humein", "तुम्हें": "tumhein",
    "करना": "karna", "करता": "karta", "करती": "karti",
    "करते": "karte", "करो": "karo", "करें": "karein",
    "देखना": "dekhna", "देखो": "dekho", "सुनना": "sunna",
    "सुनो": "suno", "कहना": "kehna", "जाना": "jana", "जाओ": "jao",
    "आना": "aana", "आओ": "aao", "रहना": "rehna", "रहा": "raha",
    "रही": "rahi", "रहे": "rahe", "चाहिए": "chahiye",
    "चाहता": "chahta", "चाहती": "chahti", "सकता": "sakta",
    "सकती": "sakti", "लेना": "lena", "देना": "dena", "लो": "lo",
    "मिलना": "milna", "मिला": "mila", "मिली": "mili",
    "वक्त": "waqt", "आज": "aaj", "कल": "kal", "अब": "ab",
    "फिर": "phir", "पहले": "pehle", "बाद": "baad", "साथ": "saath",
    "लिए": "liye", "तरह": "tarah", "जैसे": "jaise", "ऐसे": "aise",
    "वैसे": "waise", "इतना": "itna", "इतनी": "itni", "सब": "sab",
    "हर": "har", "कुछ": "kuchh", "कोई": "koi", "कभी": "kabhi",
    "हमेशा": "hamesha", "अभी": "abhi", "जल्दी": "jaldi",
    "धीरे": "dheere", "तेज़": "tez", "तेज": "tez",
    "ज़िंदगी": "zindagi", "जिंदगी": "zindagi", "दुनिया": "dunya",
    "लोग": "log", "आदमी": "aadmi", "औरत": "aurat",
    "बच्चा": "bachcha", "बच्चे": "bachche", "लड़का": "ladka",
    "लड़की": "ladki", "लड़के": "ladke", "दोस्त": "dost",
    "घर": "ghar", "शहर": "sheher", "किताब": "kitab",
    "काम": "kaam", "पैसा": "paisa", "पैसे": "paisay",
    "खाना": "khana", "पानी": "pani", "चाय": "chai",
    "मोहब्बत": "mohabbat", "खूब": "khoob", "शुक्रिया": "shukriya",
    "नमस्ते": "namaste", "धन्यवाद": "dhanyavaad", "नाम": "naam",
    "बात": "baat", "खबर": "khabar", "सवाल": "sawal", "जवाब": "jawab",
    "मुश्किल": "mushkil", "आसान": "aasaan", "सच": "sach",
    "झूठ": "jhoot", "ठीक": "theek", "गलत": "ghalat",
    "सही": "sahih", "शुरू": "shuru", "ख़त्म": "khatam",
    "खत्म": "khatam", "पहला": "pehla", "दूसरा": "dusra",
    "आखिरी": "aakhri", "गरम": "garam", "ठंडा": "thanda",
    "लंबा": "lamba", "करीब": "qareeb", "दूर": "door",
    "अंदर": "andar", "बाहर": "bahar", "ऊपर": "oopar",
    "नीचे": "neeche", "सामने": "saamne", "पीछे": "peechhe",
    "वीडियो": "video", "मोबाइल": "mobile", "चैनल": "channel",
    "दोस्तों": "dosto", "भाई": "bhai", "बहन": "behen",
    "माँ": "maan", "बाप": "baap", "बेटा": "beta", "बेटी": "beti",
    "शादी": "shadi", "नौकरी": "naukri", "मेहनत": "mehnat",
    "कामयाबी": "kamyabi", "उम्मीद": "umeed", "दिल": "dil",
    "आँख": "aankh", "आंख": "aankh", "हाथ": "haath", "सिर": "sar",
    "हिंदी": "Hindi", "उर्दू": "Urdu", "अंग्रेज़ी": "Angrezi",
    "कहानी": "kahani", "गाना": "gana", "फिल्म": "film",
    "खेल": "khel", "क्रिकेट": "cricket", "जीत": "jeet",
    "हार": "haar", "मौसम": "mausam", "बारिश": "barish",
    "धूप": "dhoop", "हवा": "hawa", "बादल": "badal",
    "सूरज": "suraj", "चाँद": "chand", "चांद": "chand",
    "ज़मीन": "zameen", "जमीन": "zameen", "आसमान": "aasmaan",
    "रास्ता": "rasta", "सड़क": "sarak", "बाज़ार": "bazar",
    "बाजार": "bazar", "दुकान": "dukan", "सुबह": "subah",
    "शाम": "sham", "रात": "raat", "दिन": "din", "हफ़्ता": "hafta",
    "हफ्ता": "hafta", "महीना": "mahina", "साल": "saal",
    "खास": "khaas", "आम": "aam", "ज़रूरी": "zaroori",
    "जरूरी": "zaroori", "मुमकिन": "mumkin", "यकीन": "yaqeen",
    "शायद": "shayad", "ज़रूर": "zaroor", "जरूर": "zaroor",
    "बिल्कुल": "bilkul", "में": "mein", "बनाएंगे": "banayenge",
    "बनाएँगे": "banayenge", "बनाएगा": "banayega", "बनाएगी": "banayegi",
    "मिलती": "milti", "मिलता": "milta", "मिलते": "milte",
    "पास": "paas", "किताबें": "kitabein", "किताबों": "kitabon",
    "बातों": "baaton", "लोगों": "logon", "बच्चों": "bachchon",
    "देखें": "dekhein", "सुनें": "sunein", "पढ़ें": "parhein",
    "लिखें": "likhein", "समझें": "samjhein", "समझ": "samajh",
    "समझा": "samjha", "समझी": "samjhi", "पढ़ना": "parhna",
    "लिखना": "likhna", "खेलना": "khelna", "खेलता": "khelta",
    "खेलती": "khelti", "देखता": "dekhta", "देखती": "dekhti",
    "देखते": "dekhte", "सुनता": "sunta", "सुनती": "sunti",
    "कहता": "kehta", "कहती": "kehti", "कहते": "kehte",
    "जाता": "jata", "जाती": "jati", "जाते": "jate", "आता": "aata",
    "आती": "aati", "आते": "aate", "रहता": "rehta", "रहती": "rehti",
    "रहते": "rehte", "होता": "hota", "होती": "hoti", "होते": "hote",
    "रखना": "rakhna", "रखता": "rakhta", "रखती": "rakhti",
    "रखो": "rakho", "रखें": "rakhein", "लगता": "lagta",
    "लगती": "lagti", "लगते": "lagte", "बनना": "banna",
    "बनता": "banta", "बनाया": "banaya", "बनाई": "banai",
    "बनाए": "banaye", "चलना": "chalna", "चलता": "chalta",
    "चलती": "chalti", "चलो": "chalo", "बैठना": "baithna",
    "बैठो": "baitho", "खड़ा": "khara", "खड़ी": "khari",
    "खड़े": "kharay", "सोना": "sona", "सोता": "sota",
    "सोती": "soti", "जागना": "jagna", "जागता": "jagta",
    "जागती": "jagti", "खाता": "khata", "खाती": "khati",
    "खाते": "khate", "पीता": "peeta", "पीती": "peeti",
    "पीते": "peete", "हंसता": "hansta", "हँसता": "hansta",
    "हंसती": "hansti", "रोता": "rota", "रोती": "roti",
    "बोलना": "bolna", "बोलता": "bolta", "बोलती": "bolti",
    "बोलो": "bolo", "बोलें": "bolein", "बताना": "batana",
    "बताओ": "batao", "बताएं": "batayen", "बताएँ": "batayen",
    "बताया": "bataya", "बताई": "batai", "दिखाना": "dikhana",
    "दिखाओ": "dikhao", "सिखाना": "sikhana", "सीखना": "seekhna",
    "खूबसूरत": "khoobsurat", "खूबसूरती": "khoobsurati", "राम": "Ram",
    "याद": "yaad", "यादें": "yaadein", "यादों": "yaadon",
    "सीखा": "seekha", "सीखें": "seekhein", "सिखाओ": "sikhao",
    "रोज़": "roz", "रोज": "roz", "पढ़ता": "parhta", "पढ़ती": "parhti",
    "पढ़ते": "parhte", "पढ़ा": "parha", "पढ़ी": "parhi",
    "गे": "ge", "गी": "gi", "गया": "gaya", "गई": "gai",
    "गए": "gaye", "किया": "kiya", "की": "ki", "किए": "kiye",
    "दिया": "diya", "दी": "di", "दिए": "diye", "लिया": "liya",
    "ली": "li", "लिए": "liye",
}


def _indic_syllable_pass(word, vowels, matras, cons, nukta_base,
                         virama, nukta, signs, block_lo, block_hi,
                         geminate_sign=None):
    """Shared Devanagari/Gurmukhi syllable parser.

    Returns (roman, unmapped). Inherent 'a' is kept medially and
    dropped at word end (final schwa deletion).
    """
    units = []  # list of [text, is_inherent_a]
    unmapped = 0
    i = 0
    n = len(word)
    geminate_next = False
    while i < n:
        ch = word[i]
        if ch in _DIGIT_MAP:
            units.append([_DIGIT_MAP[ch], False])
            i += 1
            continue
        if geminate_sign and ch == geminate_sign:
            geminate_next = True
            i += 1
            continue
        if ch in cons:
            base = cons[ch]
            j = i + 1
            if j < n and word[j] == nukta and ch in nukta_base:
                base = nukta_base[ch]
                j += 1
            if geminate_next:
                # addak gemination: single consonants double (pakka);
                # aspirate digraphs stay single in Roman convention
                # (rakho, sikh)
                if len(base) == 1:
                    base = base + base
                geminate_next = False
            if j < n and word[j] in matras:
                units.append([base + matras[word[j]], False])
                i = j + 1
            elif j < n and word[j] == virama:
                units.append([base, False])
                i = j + 1
            else:
                units.append([base + "a", True])
                i = j
            continue
        if ch in vowels:
            units.append([vowels[ch], False])
            i += 1
            continue
        if ch in matras:  # stray matra (should not happen)
            units.append([matras[ch], False])
            i += 1
            continue
        if ch in signs:
            if signs[ch]:
                units.append([signs[ch], False])
            i += 1
            continue
        if ch == virama or ch == nukta:
            i += 1
            continue
        if block_lo <= ch <= block_hi:
            unmapped += 1
            i += 1
            continue
        units.append([ch, False])
        i += 1
    # ज्ञ -> gy (Devanagari convention)
    roman = "".join(u[0] for u in units)
    roman = roman.replace("jny", "gy")
    # final schwa deletion
    if units and units[-1][1] and len(units) > 1:
        last = units[-1][0]
        roman = roman[: -len(last)] + last[:-1]
    return roman, unmapped


def _transliterate_hindi_word(word):
    if word in HINDI_WORDS:
        return HINDI_WORDS[word], 0
    return _indic_syllable_pass(
        word, _DEVA_VOWELS, _DEVA_MATRAS, _DEVA_CONS, _DEVA_NUKTA_BASE,
        _DEVA_VIRAMA, _DEVA_NUKTA, _DEVA_SIGNS, "\u0900", "\u097f")


# ---------------------------------------------------------------- Gurmukhi

_GURM_VOWELS = {
    "ਅ": "a", "ਆ": "aa", "ਇ": "i", "ਈ": "ee", "ਉ": "u", "ਊ": "oo",
    "ਏ": "e", "ਐ": "ai", "ਓ": "o", "ਔ": "au",
}
_GURM_MATRAS = {
    "ਾ": "aa", "ਿ": "i", "ੀ": "ee", "ੁ": "u", "ੂ": "oo",
    "ੇ": "e", "ੈ": "ai", "ੋ": "o", "ੌ": "au",
}
_GURM_CONS = {
    "ਕ": "k", "ਖ": "kh", "ਗ": "g", "ਘ": "gh", "ਙ": "ng",
    "ਚ": "ch", "ਛ": "chh", "ਜ": "j", "ਝ": "jh", "ਞ": "ny",
    "ਟ": "t", "ਠ": "th", "ਡ": "d", "ਢ": "dh", "ਣ": "n",
    "ਤ": "t", "ਥ": "th", "ਦ": "d", "ਧ": "dh", "ਨ": "n",
    "ਪ": "p", "ਫ": "ph", "ਬ": "b", "ਭ": "bh", "ਮ": "m",
    "ਯ": "y", "ਰ": "r", "ਲ": "l", "ਵ": "v", "ੜ": "r",
    "ਸ": "s", "ਹ": "h",
    "ਖ਼": "kh", "ਗ਼": "gh", "ਜ਼": "z", "ਫ਼": "f", "ਲ਼": "l", "ਸ਼": "sh",
}
_GURM_NUKTA_BASE = {"ਖ": "kh", "ਗ": "gh", "ਜ": "z", "ਫ": "f",
                    "ਲ": "l", "ਸ": "sh"}
_GURM_VIRAMA = "੍"
_GURM_NUKTA = "਼"
_GURM_SIGNS = {"ਂ": "n", "ੰ": "n", "ਃ": "h"}
_GURM_ADDAK = "ੱ"

PUNJABI_WORDS = {
    "ਹੈ": "hai", "ਹਨ": "han", "ਹਾਂ": "haan", "ਸੀ": "si", "ਸਨ": "san",
    "ਮੈਂ": "main", "ਅਸੀਂ": "asin", "ਤੂੰ": "tu", "ਤੁਸੀਂ": "tusin",
    "ਇਹ": "ih", "ਉਹ": "oh", "ਦਾ": "da", "ਦੀ": "di", "ਦੇ": "de",
    "ਨੂੰ": "nu", "ਤੋਂ": "ton", "ਵਿੱਚ": "vich", "ਤੇ": "te",
    "ਨੇ": "ne", "ਅਤੇ": "ate", "ਜਾਂ": "jaan", "ਵੀ": "vi",
    "ਨਹੀਂ": "nahin", "ਕੀ": "ki", "ਕਿਉਂ": "kyun", "ਕਦੋਂ": "kadon",
    "ਕਿੱਥੇ": "kitthe", "ਕਿਵੇਂ": "kiven", "ਕੌਣ": "kaun",
    "ਕਿੰਨਾ": "kinna", "ਜੇ": "je", "ਪਰ": "par", "ਤਾਂ": "taan",
    "ਬਹੁਤ": "bahut", "ਚੰਗਾ": "changa", "ਚੰਗੀ": "changi",
    "ਵੱਡਾ": "vadda", "ਵੱਡੀ": "vaddi", "ਛੋਟਾ": "chhota",
    "ਇੱਕ": "ikk", "ਦੋ": "do", "ਤਿੰਨ": "tinn", "ਚਾਰ": "chaar",
    "ਪੰਜ": "panj", "ਛੇ": "chhe", "ਸੱਤ": "satt", "ਅੱਠ": "atth",
    "ਨੌਂ": "naun", "ਦਸ": "das", "ਮੇਰਾ": "mera", "ਮੇਰੀ": "meri",
    "ਤੇਰਾ": "tera", "ਸਾਡਾ": "sada", "ਸਾਡੀ": "sadi",
    "ਤੁਹਾਡਾ": "tuhada", "ਇਸ": "is", "ਉਸ": "us", "ਮੈਨੂੰ": "mainu",
    "ਤੈਨੂੰ": "tainu", "ਸਾਨੂੰ": "sanu", "ਕਰਨਾ": "karna",
    "ਕਰਦਾ": "karda", "ਕਰਦੀ": "kardi", "ਕਰਦੇ": "karde",
    "ਵੇਖਣਾ": "vekhna", "ਸੁਣਨਾ": "sunna", "ਕਹਿਣਾ": "kehna",
    "ਜਾਣਾ": "jana", "ਆਉਣਾ": "auna", "ਰਹਿਣਾ": "rehna",
    "ਚਾਹੀਦਾ": "chahida", "ਸਕਦਾ": "sakda", "ਲੈਣਾ": "laina",
    "ਦੇਣਾ": "dena", "ਮਿਲਣਾ": "milna", "ਅੱਜ": "ajj", "ਕੱਲ੍ਹ": "kallh",
    "ਹੁਣ": "hun", "ਫਿਰ": "phir", "ਪਹਿਲਾਂ": "pehlan", "ਬਾਅਦ": "baad",
    "ਨਾਲ": "naal", "ਲਈ": "lai", "ਵਾਂਗ": "wang", "ਸਭ": "sabh",
    "ਹਰ": "har", "ਕੁਝ": "kujh", "ਕੋਈ": "koi", "ਕਦੇ": "kade",
    "ਹਮੇਸ਼ਾ": "hamesha", "ਹੁਣੇ": "hune", "ਜਲਦੀ": "jaldi",
    "ਜ਼ਿੰਦਗੀ": "zindagi", "ਦੁਨੀਆ": "dunya", "ਲੋਕ": "lok",
    "ਬੰਦਾ": "banda", "ਔਰਤ": "aurat", "ਬੱਚਾ": "bachcha",
    "ਮੁੰਡਾ": "munda", "ਕੁੜੀ": "kuri", "ਦੋਸਤ": "dost",
    "ਘਰ": "ghar", "ਸ਼ਹਿਰ": "sheher", "ਕਿਤਾਬ": "kitab",
    "ਕੰਮ": "kamm", "ਪੈਸਾ": "paisa", "ਖਾਣਾ": "khana",
    "ਪਾਣੀ": "pani", "ਚਾਹ": "chaah", "ਸ਼ੁਕਰੀਆ": "shukriya",
    "ਸਤਿ": "Sat", "ਨਾਮ": "naam", "ਗੱਲ": "gall", "ਖ਼ਬਰ": "khabar",
    "ਸਵਾਲ": "sawal", "ਜਵਾਬ": "jawab", "ਮੁਸ਼ਕਲ": "mushkil",
    "ਸੌਖਾ": "saukha", "ਸੱਚ": "sach", "ਝੂਠ": "jhooth",
    "ਠੀਕ": "theek", "ਗਲਤ": "ghalat", "ਸ਼ੁਰੂ": "shuru",
    "ਪਹਿਲਾ": "pehla", "ਦੂਜਾ": "duja", "ਆਖ਼ਰੀ": "aakhri",
    "ਨਵਾਂ": "navaan", "ਪੁਰਾਣਾ": "purana", "ਗਰਮ": "garam",
    "ਠੰਡਾ": "thanda", "ਲੰਮਾ": "lamma", "ਨੇੜੇ": "nere",
    "ਦੂਰ": "door", "ਅੰਦਰ": "andar", "ਬਾਹਰ": "bahar",
    "ਉੱਤੇ": "utte", "ਹੇਠਾਂ": "hethaan", "ਸਾਹਮਣੇ": "saamne",
    "ਪਿੱਛੇ": "pichhe", "ਵੀਡੀਓ": "video", "ਮੋਬਾਈਲ": "mobile",
    "ਭਰਾ": "bhara", "ਭੈਣ": "bhen", "ਮਾਂ": "maan", "ਪਿਉ": "piu",
    "ਪੁੱਤ": "putt", "ਧੀ": "dhi", "ਵਿਆਹ": "viaah",
    "ਨੌਕਰੀ": "naukri", "ਮਿਹਨਤ": "mehnat", "ਉਮੀਦ": "umeed",
    "ਦਿਲ": "dil", "ਅੱਖ": "akkh", "ਹੱਥ": "hatth", "ਸਿਰ": "sir",
    "ਪੰਜਾਬੀ": "Punjabi", "ਕਹਾਣੀ": "kahani", "ਗਾਣਾ": "gana",
    "ਫ਼ਿਲਮ": "film", "ਖੇਡ": "khed", "ਕ੍ਰਿਕਟ": "cricket",
    "ਜਿੱਤ": "jitt", "ਹਾਰ": "haar", "ਮੌਸਮ": "mausam",
    "ਮੀਂਹ": "meenh", "ਧੁੱਪ": "dhupp", "ਹਵਾ": "hawa",
    "ਸੂਰਜ": "suraj", "ਚੰਨ": "chann", "ਜ਼ਮੀਨ": "zameen",
    "ਅਸਮਾਨ": "asmaan", "ਰਾਹ": "raah", "ਸੜਕ": "sarak",
    "ਬਾਜ਼ਾਰ": "bazar", "ਦੁਕਾਨ": "dukan", "ਸਵੇਰ": "saver",
    "ਸ਼ਾਮ": "sham", "ਰਾਤ": "raat", "ਦਿਨ": "din",
    "ਹਫ਼ਤਾ": "hafta", "ਮਹੀਨਾ": "mahina", "ਸਾਲ": "saal",
    "ਖ਼ਾਸ": "khaas", "ਆਮ": "aam", "ਜ਼ਰੂਰੀ": "zaroori",
    "ਸ਼ਾਇਦ": "shayad", "ਜ਼ਰੂਰ": "zaroor", "ਸ੍ਰੀ": "Sri",
    "ਅਕਾਲ": "Akaal", "ਬਣਾਵਾਂਗੇ": "banavange", "ਬਣਾਵਾਂਗਾ": "banavanga",
    "ਨਵੀਂ": "navin", "ਨਵਾਂ": "navaan", "ਦੋਸਤੋ": "dosto",
    "ਮਿਲਦੀ": "mildi", "ਮਿਲਦਾ": "milda", "ਮਿਲਦੇ": "milde",
    "ਕੋਲ": "kol", "ਕਿਤਾਬਾਂ": "kitaban", "ਵੇਖੋ": "vekho",
    "ਸੁਣੋ": "suno", "ਪੜ੍ਹੋ": "parho", "ਲਿਖੋ": "likho",
    "ਸਮਝੋ": "samjho", "ਸਮਝ": "samajh", "ਪੜ੍ਹਨਾ": "parhna",
    "ਲਿਖਣਾ": "likhna", "ਖੇਡਣਾ": "khedna", "ਖੇਡਦਾ": "kheda",
    "ਵੇਖਦਾ": "vekhda", "ਵੇਖਦੀ": "vekhdi", "ਸੁਣਦਾ": "sunda",
    "ਸੁਣਦੀ": "sundi", "ਕਹਿੰਦਾ": "kehnda", "ਕਹਿੰਦੀ": "kehndi",
    "ਜਾਂਦਾ": "janda", "ਜਾਂਦੀ": "jandi", "ਆਉਂਦਾ": "aunda",
    "ਆਉਂਦੀ": "aundi", "ਰਹਿੰਦਾ": "rehnda", "ਰਹਿੰਦੀ": "rehndi",
    "ਹੁੰਦਾ": "hunda", "ਹੁੰਦੀ": "hundi", "ਰੱਖਣਾ": "rakhna",
    "ਰੱਖਦਾ": "rakhda", "ਰੱਖਦੀ": "rakhdi", "ਲੱਗਦਾ": "laggda",
    "ਲੱਗਦੀ": "laggdi", "ਬਣਨਾ": "banna", "ਬਣਦਾ": "banda",
    "ਬਣਾਇਆ": "banaya", "ਬਣਾਈ": "banai", "ਚੱਲਣਾ": "challna",
    "ਚੱਲਦਾ": "challda", "ਚੱਲਦੀ": "challdi", "ਬੈਠਣਾ": "baithna",
    "ਖੜ੍ਹਾ": "kharha", "ਖੜ੍ਹੀ": "kharhi", "ਸੌਣਾ": "sauna",
    "ਸੌਂਦਾ": "saunda", "ਸੌਂਦੀ": "saundi", "ਜਾਗਣਾ": "jagna",
    "ਜਾਗਦਾ": "jagda", "ਜਾਗਦੀ": "jagdi", "ਖਾਂਦਾ": "khanda",
    "ਖਾਂਦੀ": "khandi", "ਪੀਂਦਾ": "peenda", "ਪੀਂਦੀ": "peendi",
    "ਹੱਸਦਾ": "hassda", "ਹੱਸਦੀ": "hassdi", "ਰੋਂਦਾ": "ronda",
    "ਰੋਂਦੀ": "rondi", "ਬੋਲਣਾ": "bolna", "ਬੋਲਦਾ": "bolda",
    "ਬੋਲਦੀ": "boldi", "ਬੋਲੋ": "bolo", "ਦੱਸਣਾ": "dassna",
    "ਦੱਸੋ": "dasso", "ਦੱਸਿਆ": "dassya", "ਵਿਖਾਉਣਾ": "vikhauna",
    "ਸਿਖਾਉਣਾ": "sikhauna", "ਸਿੱਖਣਾ": "sikhna", "ਸਿੱਖਿਆ": "sikhya",
    "ਗਿਆ": "gya", "ਗਈ": "gai", "ਗਏ": "gaye", "ਕੀਤਾ": "keeta",
    "ਕੀਤੀ": "keeti", "ਦਿੱਤਾ": "ditta", "ਦਿੱਤੀ": "ditti",
    "ਲਿਆ": "lya", "ਲਈ": "lai", "ਕਾਮਯਾਬੀ": "kamyabi",
    "ਕਾਮਯਾਬ": "kamyab", "ਨਾਕਾਮੀ": "nakami", "ਮਿਹਨਤ": "mehnat",
    "ਸੋਹਣੀ": "sohni", "ਸੋਹਣਾ": "sohna", "ਸੋਹਣੇ": "sohne",
    "ਪੱਕਾ": "pakka", "ਪੱਕੀ": "pakki", "ਪੱਕੇ": "pakke",
    "ਹਨ": "han", "ਰੋਜ਼": "roz", "ਪੜ੍ਹਦਾ": "parhda",
    "ਪੜ੍ਹਦੀ": "parhdi", "ਪੜ੍ਹਦੇ": "parhde",
}


def _transliterate_punjabi_word(word):
    if word in PUNJABI_WORDS:
        return PUNJABI_WORDS[word], 0
    return _indic_syllable_pass(
        word, _GURM_VOWELS, _GURM_MATRAS, _GURM_CONS, _GURM_NUKTA_BASE,
        _GURM_VIRAMA, _GURM_NUKTA, _GURM_SIGNS, "\u0a00", "\u0a7f",
        geminate_sign=_GURM_ADDAK)


# ---------------------------------------------------------------- public API

_SCRIPT_RANGES = (
    ("ur", "\u0600", "\u06ff"),
    ("hi", "\u0900", "\u097f"),
    ("pa", "\u0a00", "\u0a7f"),
)

_WORD_ENGINES = {
    "ur": _transliterate_urdu_word,
    "hi": _transliterate_hindi_word,
    "pa": _transliterate_punjabi_word,
}

_TOKEN_RE = re.compile(r"(\s+)")


def detect_script(text):
    """Return 'ur', 'hi', 'pa' or 'roman' by majority script block."""
    counts = {"ur": 0, "hi": 0, "pa": 0}
    for ch in text:
        for name, lo, hi in _SCRIPT_RANGES:
            if lo <= ch <= hi and ch not in _DIGIT_MAP:
                counts[name] += 1
                break
    best = max(counts, key=counts.get)
    return best if counts[best] > 0 else "roman"


def _word_script(word):
    return detect_script(word)


def transliterate(text, script="auto"):
    """Transliterate text into Roman script.

    Returns (roman_text, stats) where stats has 'script' (resolved),
    'unmapped_chars' and 'words'. Roman-script words pass through
    unchanged; digits and Urdu/Indic punctuation are normalized.
    """
    text = unicodedata.normalize("NFC", text)
    resolved = detect_script(text) if script == "auto" else script
    if resolved == "roman":
        return _map_digits_punct(text), {
            "script": "roman", "unmapped_chars": 0, "words": 0}
    tokens = _TOKEN_RE.split(text)
    out = []
    unmapped = 0
    words = 0
    for tok in tokens:
        if not tok or tok.isspace():
            out.append(tok)
            continue
        words += 1
        ws = _word_script(tok) if script == "auto" else script
        if ws == "roman":
            out.append(_map_digits_punct(tok))
            continue
        # split leading/trailing punctuation from the word core;
        # combining marks (matras, nukta, diacritics) belong to the core
        def _word_char(ch):
            return (ch.isalnum() or ch in _DIGIT_MAP
                    or unicodedata.category(ch).startswith("M"))

        lead = ""
        trail = ""
        core = tok
        while core and not _word_char(core[0]):
            lead += core[0]
            core = core[1:]
        while core and not _word_char(core[-1]):
            trail = core[-1] + trail
            core = core[:-1]
        if not core:
            out.append(_map_digits_punct(tok))
            continue
        roman, un = _WORD_ENGINES[ws](core)
        unmapped += un
        out.append(_map_digits_punct(lead) + roman + _map_digits_punct(trail))
    return "".join(out), {
        "script": resolved, "unmapped_chars": unmapped, "words": words}
