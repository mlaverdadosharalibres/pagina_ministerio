import unittest
from datetime import datetime, timezone
from site_builder.activity_dates import current_activities

class ActivityDatesTests(unittest.TestCase):
    countries = {'cl': {'nombre': 'Chile'}, 'ec': {'nombre': 'Ecuador'}}
    churches = {'central': {'pais': 'cl'}, 'calderon': {'pais': 'ec'}}

    def test_expiration_uses_each_country_day(self):
        now = datetime(2026, 12, 2, 3, 30, tzinfo=timezone.utc)
        items = [{'id': key, 'congregacion': key, 'fecha': '2026-12-01'} for key in self.churches]
        result = current_activities(items, self.churches, self.countries, now=now)
        self.assertEqual([r['id'] for r in result], ['calderon'])
        self.assertEqual(result[0]['timezone'], 'America/Guayaquil')
        self.assertNotIn('timezone', items[0])

    def test_future_and_unconfirmed_remain_and_history_is_not_deleted(self):
        now = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)
        items = [{'congregacion': 'central', 'fecha': d} for d in ['2026-11-07', '2026-12-01', '2027-01-01', '']]
        result = current_activities(items, self.churches, self.countries, now=now)
        self.assertEqual([r['fecha'] for r in result], ['2026-12-01', '2027-01-01', ''])
        self.assertEqual(len(items), 4)

    def test_weekly_series_expires_only_after_last_day(self):
        items = [{'congregacion': 'central', 'hasta': '2026-12-31'}, {'congregacion': 'central', 'hasta': ''}]
        end = datetime(2027, 1, 1, 2, 59, tzinfo=timezone.utc)
        after = datetime(2027, 1, 1, 3, 0, tzinfo=timezone.utc)
        self.assertEqual(len(current_activities(items, self.churches, self.countries, 'hasta', end)), 2)
        self.assertEqual(len(current_activities(items, self.churches, self.countries, 'hasta', after)), 1)
