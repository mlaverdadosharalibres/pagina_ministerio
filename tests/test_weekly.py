import tempfile
import unittest
from pathlib import Path
from site_builder.weekly import load_weekly
from site_builder.data import ContentError


class WeeklyTests(unittest.TestCase):
    def load(self, extra='', church='central', time='09:00'):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'agenda_semanal.ini').write_text(
                f'[estudio]\ntitulo = Estudio\ndia = Domingos\nhora = {time}\n'
                f'lugar = Templo\ncongregacion = {church}\n{extra}', encoding='utf-8')
            return load_weekly(root, {'central': {}})

    def test_optional_fields_and_end_time(self):
        item = self.load('fin = 10:30')[0]
        self.assertEqual(item['fin'], '10:30')
        self.assertEqual(item['periodo'], '')

    def test_invalid_time_or_reversed_interval(self):
        for time, extra in [('25:00', ''), ('09:00', 'fin = 08:00')]:
            with self.subTest(time=time, extra=extra), self.assertRaises(ContentError):
                self.load(extra, time=time)

    def test_unknown_church(self):
        with self.assertRaises(ContentError):
            self.load(church='missing')

    def test_optional_expiry_date(self):
        self.assertEqual(self.load('hasta = 2026-12-31')[0]['hasta'], '2026-12-31')
        with self.assertRaises(ContentError):
            self.load('hasta = 2026-02-31')
