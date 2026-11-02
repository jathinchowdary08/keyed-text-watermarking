import unittest
from detector import score,tokens,word_color
from watermarker import watermark,changed_word_positions
class DetectorTests(unittest.TestCase):
    def setUp(self): self.k=bytes.fromhex('00'*32)
    def test_repeated_single_word(self):
        for word in ('apple','boat','luggage'):
            s=score((word+' ')*100,self.k,0.6)
            self.assertIn(s['green_fraction'],(0.0,1.0))
            self.assertEqual(s['distinct_normalized_words'],1)
            self.assertEqual(s['word_occurrences'],100)
    def test_threshold_strict(self):
        # Score equal to threshold: 1 green of 2 distinct-colored tokens
        green=next(str(i) for i in range(100) if word_color(str(i),self.k)==1)
        red=next(str(i) for i in range(100) if word_color(str(i),self.k)==0)
        self.assertFalse(score(green+' '+red,self.k,0.5)['flagged'])
    def test_unicode_case_punct(self):
        self.assertEqual(tokens('Ｂｏｏｋ Book book!!! naïve NAÏVE 2026'),['book','book','book','naïve','naïve','2026'])
        self.assertEqual(tokens('re-enter O’Neil foo_bar'),['re','enter','o’neil','foo','bar'])
    def test_empty(self):
        with self.assertRaisesRegex(ValueError,'NO_WORDS'):score('!!! \u200b',self.k,0.6)
    def test_changes(self):
        self.assertEqual(changed_word_positions('Blue book now.','Green book now.'),1)
    def test_watermark_monotonic(self):
        w=watermark('A simple test can show the result. The result is important.',self.k,.55,.65)
        self.assertGreaterEqual(w['after']['green_fraction'],w['before']['green_fraction'])
    def test_apostrophes(self):
        # Straight and curly apostrophes both stay inside one word
        self.assertEqual(tokens("don't"),["don't"])
        self.assertEqual(tokens('don’t'),['don’t'])
        # They are not merged, so the two spellings are separate words
        self.assertNotEqual(tokens("don't"),tokens('don’t'))
    def test_zero_width_splits_word(self):
        # A hidden zero-width space breaks one word into two (Milestone 2 attack)
        self.assertEqual(tokens('wa​termark'),['wa','termark'])
        self.assertEqual(score('wa​termark',self.k,0.65)['word_occurrences'],2)
    def test_exact_threshold_065(self):
        green=next(str(i) for i in range(100) if word_color(str(i),self.k)==1)
        red=next(str(i) for i in range(100) if word_color(str(i),self.k)==0)
        s=score(' '.join([green]*13+[red]*7),self.k,0.65)
        self.assertAlmostEqual(s['green_fraction'],0.65)
        self.assertFalse(s['flagged'])
if __name__=='__main__': unittest.main(verbosity=2)
