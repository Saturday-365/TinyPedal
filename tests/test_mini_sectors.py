import tempfile
import unittest
from pathlib import Path

from tinypedal.process.mini_sectors import (
    MiniSectors, mini_sector_status, sector_layout, split_times,
)
from tinypedal.userfile.mini_sectors import MiniSectorFile


class MiniSectorTest(unittest.TestCase):
    def setUp(self):
        self.layout = sector_layout((100, 300, 600), 2)
        self.timing = MiniSectors(self.layout, 10)

    def test_split_layout(self):
        self.assertEqual(self.layout, ((50, 100), (200, 300), (450, 600)))
        points = (0, 25, 25, 100, 225, 215, 600, 630)
        self.assertEqual(sector_layout((100, 300, 600), 2, points),
                         ((25, 100), (215, 225, 300), (600,)))

    def test_status_priority_and_threshold(self):
        for time_ms, personal, session, expected in (
            (0, 0, 0, "pending"),
            (4800, 0, 0, "no_reference"),
            (4999, 5000, 5100, "personal_best"),
            (5050, 5000, 5100, "session_best"),
            (5000, 5000, 5000, "normal"),
            (5499, 5000, 0, "normal"),
            (5500, 5000, 0, "slow"),
            (5500, 5000, 5600, "session_best"),
        ):
            with self.subTest(time_ms=time_ms, session=session):
                self.assertEqual(mini_sector_status(time_ms, personal, session, 10), expected)
        self.assertEqual(mini_sector_status(5500, 5000, 0, 15), "normal")

    def test_live_and_completed_interpolation(self):
        trace = ((0, 0), (40, 2), (120, 6), (200, 10), (300, 15), (400, 20), (500, 25), (600, 30.001))
        times = split_times(trace, self.timing.endpoints)
        self.assertEqual(sum(times), 30001)
        for sample in trace:
            self.timing.advance(*sample)
        self.assertEqual(self.timing.times, times)
        self.assertEqual(times[:4], [2500, 2500, 5000, 5000])
        self.assertFalse(any(self.timing.personal))
        self.assertFalse(any(self.timing.session))
        self.assertFalse(split_times(trace[:-1], self.timing.endpoints))
        self.assertFalse(split_times(trace[1:], self.timing.endpoints))
        self.assertFalse(split_times((*trace[:-1], (600, float("nan"))), self.timing.endpoints))

    def test_skipped_samples_do_not_produce_false_gaps(self):
        self.timing.reference = [2500, 2500, 5000, 5000, 7500, 7500]
        self.timing.advance(50, 2.3)
        self.timing.advance(80, 4)
        self.timing.advance(70, 5)
        self.assertEqual(self.timing.compare(self.timing.times)[0][1], -200)
        self.timing.advance(220, 11)
        self.timing.advance(300, 15)
        self.assertEqual(self.timing.times[1:4], [0, 0, 0])
        self.assertIsNone(self.timing.compare(self.timing.times)[1][1])

    def test_independent_sector_gaps_and_records(self):
        self.timing.reference = [5000] * 6
        self.timing.update_bests([5000] * 6, session=False)
        self.timing.update_bests([5200] * 6)
        times = [4990, 5100, 5300, 5500, 4900, 4900]
        rows = self.timing.compare(times)
        self.timing.update_bests(times)
        self.assertEqual(rows[0], (("personal_best", "session_best"), 90))
        self.assertEqual(rows[1], (("normal", "slow"), 800))
        self.assertEqual(rows[2][1], -200)
        self.assertEqual(self.timing.personal[:2], [4990, 5000])
        self.assertEqual(self.timing.session[:2], [4990, 5100])

    def test_reload_session_and_layout_isolation(self):
        with tempfile.TemporaryDirectory() as folder:
            self.timing.update_bests([5000] * 6, session=False)
            self.timing.update_bests([5100] * 6)
            MiniSectorFile(folder, "Test - GT3", True).save(self.timing, (10, 250, 2))
            records = MiniSectorFile(folder, "Test - GT3", True)
            self.assertEqual(records.sector_lines(600), (100, 300, 600))
            self.assertFalse(records.sector_lines(610))
            same = MiniSectors(self.layout, 10)
            records.restore(same, (10, 260, 2))
            self.assertEqual(same.session, self.timing.session)
            restarted = MiniSectors(self.layout, 10)
            records.restore(restarted, (10, 30, 0))
            self.assertEqual(restarted.personal, self.timing.personal)
            self.assertFalse(any(restarted.session))
            changed = MiniSectors(sector_layout((105, 300, 600), 2), 10)
            records.restore(changed, (10, 260, 2))
            self.assertFalse(any(changed.personal))

    def test_disable_saving(self):
        with tempfile.TemporaryDirectory() as folder:
            MiniSectorFile(folder, "Test - GT3", False).save(self.timing, (10, 250, 2))
            self.assertFalse(list(Path(folder).iterdir()))
