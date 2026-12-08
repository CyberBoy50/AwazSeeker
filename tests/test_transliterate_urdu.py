import unittest

from awazseeker.transliterate import transliterate


def ur(text):
    return transliterate(text, script="ur")[0]


class TestUrduDictionaryWords(unittest.TestCase):
    def test_auxiliaries(self):
        self.assertEqual(ur("ہے"), "hai")
        self.assertEqual(ur("ہیں"), "hain")
        self.assertEqual(ur("تھا"), "tha")
        self.assertEqual(ur("تھی"), "thi")

    def test_pronouns_and_postpositions(self):
        self.assertEqual(ur("میں"), "mein")
        self.assertEqual(ur("ہم"), "hum")
        self.assertEqual(ur("آپ"), "aap")
        self.assertEqual(ur("یہ"), "yeh")
        self.assertEqual(ur("وہ"), "woh")
        self.assertEqual(ur("کا"), "ka")
        self.assertEqual(ur("کی"), "ki")
        self.assertEqual(ur("کے"), "ke")
        self.assertEqual(ur("کو"), "ko")
        self.assertEqual(ur("سے"), "se")
        self.assertEqual(ur("پر"), "par")
        self.assertEqual(ur("اور"), "aur")

    def test_question_words(self):
        self.assertEqual(ur("کیا"), "kya")
        self.assertEqual(ur("کیوں"), "kyun")
        self.assertEqual(ur("کہاں"), "kahan")
        self.assertEqual(ur("کیسے"), "kaise")
        self.assertEqual(ur("کون"), "kaun")
        self.assertEqual(ur("کتنا"), "kitna")

    def test_common_nouns(self):
        self.assertEqual(ur("کتاب"), "kitab")
        self.assertEqual(ur("زندگی"), "zindagi")
        self.assertEqual(ur("دنیا"), "dunya")
        self.assertEqual(ur("دوست"), "dost")
        self.assertEqual(ur("گھر"), "ghar")
        self.assertEqual(ur("وقت"), "waqt")
        self.assertEqual(ur("محبت"), "mohabbat")
        self.assertEqual(ur("پاکستان"), "Pakistan")
        self.assertEqual(ur("لاہور"), "Lahore")

    def test_verb_forms(self):
        self.assertEqual(ur("کرتا"), "karta")
        self.assertEqual(ur("کرتی"), "karti")
        self.assertEqual(ur("چاہیے"), "chahiye")
        self.assertEqual(ur("سکتا"), "sakta")
        self.assertEqual(ur("ملتی"), "milti")
        self.assertEqual(ur("پڑھتا"), "parhta")

    def test_numbers_words(self):
        self.assertEqual(ur("ایک"), "ek")
        self.assertEqual(ur("تین"), "teen")
        self.assertEqual(ur("پانچ"), "paanch")
        self.assertEqual(ur("دس"), "das")


class TestUrduSentences(unittest.TestCase):
    def test_greeting_sentence(self):
        self.assertEqual(
            ur("السلام علیکم دوستو، آج ہم ایک نئی ویڈیو بنائیں گے۔"),
            "Assalam Alaikum dosto, aaj hum ek nai video banayen ge.")

    def test_book_sentence(self):
        self.assertEqual(
            ur("یہ کتاب بہت اچھی ہے اور زندگی خوبصورت ہے۔"),
            "yeh kitab bohat achi hai aur zindagi khoobsurat hai.")

    def test_mehnat_sentence(self):
        self.assertEqual(
            ur("محنت سے کامیابی ملتی ہے۔"),
            "mehnat se kamyabi milti hai.")

    def test_digits_normalized(self):
        self.assertEqual(
            ur("میرے پاس ۵ کتابیں ہیں۔"),
            "mere paas 5 kitabein hain.")

    def test_question_mark_normalized(self):
        self.assertEqual(ur("آپ کیسے ہیں؟"), "aap kaise hain?")

    def test_roman_words_passthrough(self):
        self.assertEqual(
            ur("یہ video بہت اچھی ہے"),
            "yeh video bohat achi hai")


class TestUrduLetterFallback(unittest.TestCase):
    def test_aspiration_digraph(self):
        # بھائی is in the dictionary; an unknown aspirated word still maps
        self.assertEqual(ur("بھائی"), "bhai")

    def test_unknown_word_readable(self):
        # سفارتخانہ (embassy) is not in the dictionary: rule-based output
        # must be readable Roman with no leftover Urdu characters.
        out = ur("سفارتخانہ")
        self.assertTrue(out.isascii(), out)
        self.assertNotIn(" ", out)

    def test_no_urdu_chars_left(self):
        out = ur("کمپیوٹر سائنس ایک دلچسپ مضمون ہے")
        self.assertTrue(out.isascii(), out)

    def test_shadda_doubles_consonant(self):
        out = ur("محبّت")
        self.assertEqual(out, "mohabbat")

    def test_diacritics_stripped_before_lookup(self):
        self.assertEqual(ur("کِتاب"), "kitab")

    def test_arabic_variant_letters_normalized(self):
        # Arabic-style ي and ك normalize to Urdu forms before lookup
        self.assertEqual(ur("كي"), "ki")

    def test_unmapped_count_zero_for_normal_text(self):
        _, stats = transliterate("یہ کتاب اچھی ہے", script="ur")
        self.assertEqual(stats["unmapped_chars"], 0)
        self.assertEqual(stats["script"], "ur")


if __name__ == "__main__":
    unittest.main()
