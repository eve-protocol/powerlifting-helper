"""April V4: ensure split-week continuity and the approved training dose."""
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from powerlifting.program_workload import calculate_weekly_workload
from powerlifting.programs import load_program_file


class AprilPrep(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blocks = [load_program_file(ROOT / 'programs' / f'april_2027_{i}_v1.yaml')
                      for i in range(1, 5)]

    def test_global_weeks(self):
        self.assertEqual([p['weeks'] for p in self.blocks], [4, 7, 4, 3])
        dates, tests = [], []
        offset = 0
        for p in self.blocks:
            for d in p['workouts']:
                w = offset + d['week']
                self.assertEqual(d['global_week'], w)
                self.assertTrue(d['name'].startswith(f'W{w:02} '))
                start = date(2026, 12, 14) + timedelta(weeks=w-1)
                day = date.fromisoformat(d['planned_date'])
                self.assertIn((day-start).days, range(7))
                dates.append(day)
                names = [e['name'] for e in d['exercises']]
                if 'Romanian Deadlift (Barbell)' in names:
                    self.assertEqual(names.index('Romanian Deadlift (Barbell)'),
                                     names.index('Sumo Deadlift (Barbell)') + 1)
                for e in d['exercises']:
                    for s in e['sets']:
                        if s.get('checkpoint'):
                            tests.append(w)
                            self.assertIn('REP TEST', d['name'])
            offset += p['weeks']
        self.assertEqual(len(dates), 84)
        self.assertEqual(dates, sorted(set(dates)))
        self.assertEqual(dates[-1], date(2027, 4, 17))
        self.assertEqual(tests, [4]*3 + [11]*3)

    def test_volume_and_command_single_basis(self):
        totals = [v['total'] for p in self.blocks for v in calculate_weekly_workload(p).values()]
        self.assertEqual([t['tonnage_low'] for t in totals], [
            13402.5, 16155, 16515, 15680, 15965, 17240, 17600, 16272.5, 15437.5,
            15875, 15320, 15537.5, 15935, 15502.5, 15222.5, 15367.5, 15697.5, 9267.5])
        self.assertEqual(sum(t['unanchored_sets'] for t in totals), 0)
        for prev, cur in zip(totals, totals[1:-1]):
            self.assertGreaterEqual(cur['tonnage_low'], .90 * prev['tonnage_low'])
        for key in ('sets', 'reps', 'tonnage_low'):
            normal = sum(t[key] for t in totals[1:-1]) / 16
            self.assertGreaterEqual(totals[-1][key], .5 * max(normal, totals[-2][key]))
