from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Word
from .seed import WORDS


class WordPageTests(TestCase):
    def setUp(self):
        Word.objects.create(cebuano='Salamat', english='Thank you', korean='감사합니다', romanization='gamsahamnida',
                            category='greetings', part_of_speech='phrase', meaning='Say thanks.', example='Salamat kaayo.', example_en='Thanks a lot.')
        Word.objects.create(cebuano='Tubig', english='Water', korean='물', romanization='mul', category='food', meaning='Drinking water.')
        self.url = reverse('language:language')

    def test_grouped_page_shows_all_three_languages_and_meaning(self):
        html = self.client.get(self.url).content.decode()
        for text in ['Salamat', 'Thank you', '감사합니다', 'gamsahamnida', 'Say thanks.', 'Thanks a lot.', 'Greetings &amp; courtesy', 'Food &amp; drink']:
            self.assertIn(text, html)
        self.assertIn('2 words', html)

    def test_search_in_each_language_and_in_meaning(self):
        for q in ['salamat', 'thank', '감사', 'gamsa', 'drinking']:
            self.assertEqual(self.client.get(self.url, {'q': q}).context['count'], 1, q)
        self.assertIn('No words found', self.client.get(self.url, {'q': 'zzzz'}).content.decode())

    def test_category_filter_and_bad_category(self):
        html = self.client.get(self.url, {'category': 'food'}).content.decode()
        self.assertIn('Tubig', html)
        self.assertNotIn('Salamat', html)
        self.assertEqual(self.client.get(self.url, {'category': 'bogus'}).context['count'], 2)

    def test_nav_and_home_link(self):
        self.assertIn(self.url, self.client.get(reverse('home:home')).content.decode())


class SeedTests(TestCase):
    def test_seed_is_repeatable_and_complete(self):
        call_command('seed_data', stdout=StringIO())
        n = Word.objects.count()
        call_command('seed_data', stdout=StringIO())
        self.assertEqual(Word.objects.count(), n)
        self.assertEqual(n, len(WORDS))
        self.assertGreaterEqual(n, 100)

    def test_every_word_has_all_three_languages_and_a_category(self):
        valid = {k for k, _ in Word.CATEGORIES}
        seen = set()
        for ceb, en, ko, rom, cat, pos, meaning, ex, ex_en in WORDS:
            self.assertTrue(ceb and en and ko and rom, ceb)
            self.assertTrue(any('가' <= ch <= '힣' for ch in ko), f'{ceb}: Korean has no Hangul')
            self.assertIn(cat, valid, ceb)
            self.assertFalse(bool(ex) != bool(ex_en), f'{ceb}: example and translation go together')
            key = (ceb, en)
            self.assertNotIn(key, seen, f'duplicate {key}')
            seen.add(key)
        self.assertEqual({w[4] for w in WORDS}, valid)           # every category has words
