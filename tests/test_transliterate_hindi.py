import unittest

from awazseeker.transliterate import transliterate


def hi(text):
    return transliterate(text, script="hi")[0]


class TestHindiDictionaryWords(unittest.TestCase):
    def test_auxiliaries(self):
        self.assertEqual(hi("है"), "hai")
        self.assertEqual(hi("हैं"), "hain")
        self.assertEqual(hi("था"), "tha")
        self.assertEqual(hi("होगा"), "hoga")

    def test_pronouns_and_postpositions(self):
        self.assertEqual(hi("मैं"), "main")
        self.assertEqual(hi("हम"), "hum")
        self.assertEqual(hi("आप"), "aap")
        self.assertEqual(hi("यह"), "yeh")
        self.assertEqual(hi("वह"), "woh")
        self.assertEqual(hi("में"), "mein")
        self.assertEqual(hi("का"), "ka")
        self.assertEqual(hi("की"), "ki")
        self.assertEqual(hi("के"), "ke")
        self.assertEqual(hi("और"), "aur")

    def test_question_words(self):
        self.assertEqual(hi("क्या"), "kya")
        self.assertEqual(hi("क्यों"), "kyun")
        self.assertEqual(hi("कहाँ"), "kahan")
        self.assertEqual(hi("कैसे"), "kaise")

    def test_common_nouns(self):
        self.assertEqual(hi("किताब"), "kitab")
        self.assertEqual(hi("ज़िंदगी"), "zindagi")
        self.assertEqual(hi("दुनिया"), "dunya")
        self.assertEqual(hi("दोस्त"), "dost")
        self.assertEqual(hi("घर"), "ghar")
        self.assertEqual(hi("खूबसूरत"), "khoobsurat")

    def test_verb_forms(self):
        self.assertEqual(hi("करता"), "karta")
        self.assertEqual(hi("चाहिए"), "chahiye")
        self.assertEqual(hi("मिलती"), "milti")
        self.assertEqual(hi("बनाएंगे"), "banayenge")


class TestHindiSentences(unittest.TestCase):
    def test_greeting_sentence(self):
        self.assertEqual(
            hi("नमस्ते दोस्तों, आज हम एक नई वीडियो बनाएंगे।"),
            "namaste dosto, aaj hum ek nai video banayenge.")

    def test_book_sentence(self):
        self.assertEqual(
            hi("यह किताब बहुत अच्छी है।"),
            "yeh kitab bohat achi hai.")

    def test_mehnat_sentence(self):
        self.assertEqual(
            hi("मेहनत से कामयाबी मिलती है।"),
            "mehnat se kamyabi milti hai.")

    def test_digits_normalized(self):
        self.assertEqual(
            hi("मेरे पास ५ किताबें हैं।"),
            "mere paas 5 kitabein hain.")

    def test_danda_becomes_period(self):
        self.assertTrue(hi("यह सच है।").endswith("."))


class TestHindiSyllableEngine(unittest.TestCase):
    def test_independent_vowels(self):
        self.assertEqual(hi("अब"), "ab")
        self.assertEqual(hi("आम"), "aam")

    def test_matras(self):
        self.assertEqual(hi("किताब"), "kitab")
        self.assertEqual(hi("दुनिया"), "dunya")

    def test_virama_conjuncts(self):
        self.assertEqual(hi("ज्ञान"), "gyaan")
        self.assertEqual(hi("क्षत्रिय"), "kshatriy")
        self.assertEqual(hi("त्रिशूल"), "trishool")

    def test_final_schwa_deletion(self):
        self.assertEqual(hi("कमल"), "kamal")
        self.assertEqual(hi("नगर"), "nagar")

    def test_proper_noun_dictionary(self):
        self.assertEqual(hi("राम"), "Ram")

    def test_nukta_letters(self):
        self.assertEqual(hi("ज़रूर"), "zaroor")
        self.assertEqual(hi("फ़िल्म"), "film")

    def test_no_devanagari_left(self):
        out = hi("कंप्यूटर विज्ञान एक रोचक विषय है")
        self.assertTrue(out.isascii(), out)

    def test_unmapped_zero_for_normal_text(self):
        _, stats = transliterate("यह किताब अच्छी है", script="hi")
        self.assertEqual(stats["unmapped_chars"], 0)
        self.assertEqual(stats["script"], "hi")


if __name__ == "__main__":
    unittest.main()
