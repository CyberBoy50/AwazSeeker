import unittest

from awazseeker.transliterate import transliterate


def pa(text):
    return transliterate(text, script="pa")[0]


class TestPunjabiDictionaryWords(unittest.TestCase):
    def test_auxiliaries(self):
        self.assertEqual(pa("ਹੈ"), "hai")
        self.assertEqual(pa("ਹਨ"), "han")
        self.assertEqual(pa("ਸੀ"), "si")

    def test_pronouns_and_postpositions(self):
        self.assertEqual(pa("ਮੈਂ"), "main")
        self.assertEqual(pa("ਅਸੀਂ"), "asin")
        self.assertEqual(pa("ਤੁਸੀਂ"), "tusin")
        self.assertEqual(pa("ਇਹ"), "ih")
        self.assertEqual(pa("ਉਹ"), "oh")
        self.assertEqual(pa("ਦਾ"), "da")
        self.assertEqual(pa("ਦੀ"), "di")
        self.assertEqual(pa("ਵਿੱਚ"), "vich")
        self.assertEqual(pa("ਨੂੰ"), "nu")
        self.assertEqual(pa("ਅਤੇ"), "ate")

    def test_question_words(self):
        self.assertEqual(pa("ਕੀ"), "ki")
        self.assertEqual(pa("ਕਿਉਂ"), "kyun")
        self.assertEqual(pa("ਕਿੱਥੇ"), "kitthe")
        self.assertEqual(pa("ਕੌਣ"), "kaun")

    def test_common_nouns(self):
        self.assertEqual(pa("ਕਿਤਾਬ"), "kitab")
        self.assertEqual(pa("ਜ਼ਿੰਦਗੀ"), "zindagi")
        self.assertEqual(pa("ਦੋਸਤ"), "dost")
        self.assertEqual(pa("ਘਰ"), "ghar")
        self.assertEqual(pa("ਕਾਮਯਾਬੀ"), "kamyabi")

    def test_verb_forms(self):
        self.assertEqual(pa("ਕਰਦਾ"), "karda")
        self.assertEqual(pa("ਮਿਲਦੀ"), "mildi")
        self.assertEqual(pa("ਬਣਾਵਾਂਗੇ"), "banavange")
        self.assertEqual(pa("ਪੜ੍ਹਦਾ"), "parhda")


class TestPunjabiSentences(unittest.TestCase):
    def test_greeting_sentence(self):
        self.assertEqual(
            pa("ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ ਦੋਸਤੋ, ਅੱਜ ਅਸੀਂ ਨਵੀਂ ਵੀਡੀਓ ਬਣਾਵਾਂਗੇ।"),
            "Sat Sri Akaal dosto, ajj asin navin video banavange.")

    def test_mehnat_sentence(self):
        self.assertEqual(
            pa("ਮਿਹਨਤ ਨਾਲ ਕਾਮਯਾਬੀ ਮਿਲਦੀ ਹੈ।"),
            "mehnat naal kamyabi mildi hai.")

    def test_digits_normalized(self):
        self.assertEqual(
            pa("ਮੇਰੇ ਕੋਲ ੫ ਕਿਤਾਬਾਂ ਹਨ।"),
            "mere kol 5 kitaban han.")


class TestPunjabiSyllableEngine(unittest.TestCase):
    def test_addak_gemination_single_consonant(self):
        self.assertEqual(pa("ਪੱਕਾ"), "pakka")

    def test_addak_aspirate_stays_single(self):
        self.assertEqual(pa("ਰੱਖੋ"), "rakho")

    def test_final_schwa_deletion(self):
        self.assertEqual(pa("ਕਮਲ"), "kamal")

    def test_no_gurmukhi_left(self):
        out = pa("ਕੰਪਿਊਟਰ ਵਿਗਿਆਨ ਇੱਕ ਦਿਲਚਸਪ ਵਿਸ਼ਾ ਹੈ")
        self.assertTrue(out.isascii(), out)

    def test_unmapped_zero_for_normal_text(self):
        _, stats = transliterate("ਇਹ ਕਿਤਾਬ ਚੰਗੀ ਹੈ", script="pa")
        self.assertEqual(stats["unmapped_chars"], 0)
        self.assertEqual(stats["script"], "pa")


class TestScriptDetection(unittest.TestCase):
    def test_detect_urdu(self):
        _, stats = transliterate("یہ کتاب اچھی ہے")
        self.assertEqual(stats["script"], "ur")

    def test_detect_hindi(self):
        _, stats = transliterate("यह किताब अच्छी है")
        self.assertEqual(stats["script"], "hi")

    def test_detect_punjabi(self):
        _, stats = transliterate("ਇਹ ਕਿਤਾਬ ਚੰਗੀ ਹੈ")
        self.assertEqual(stats["script"], "pa")

    def test_detect_roman_passthrough(self):
        out, stats = transliterate("Hello world, this is a test.")
        self.assertEqual(out, "Hello world, this is a test.")
        self.assertEqual(stats["script"], "roman")

    def test_mixed_roman_and_urdu(self):
        out, _ = transliterate("یہ video بہت اچھی ہے")
        self.assertEqual(out, "yeh video bohat achi hai")


if __name__ == "__main__":
    unittest.main()
