"""Run with python -m unittest discover -s tests."""
import sys
import unittest
from pathlib import Path
from types import ModuleType

# Load the standalone calculator without importing Home Assistant.
package = ModuleType("lottery")
package.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components/loteria_monitor")]
sys.modules["lottery"] = package

from lottery.draw import CATEGORIES, Draw, category_progress, parse_file, participation


class DrawTest(unittest.TestCase):
    def test_categories(self):
        for key, (_, start, stop) in CATEGORIES.items():
            with self.subTest(key=key):
                self.assertEqual(category_progress(key, None, set())["drawn"], 0)
                balls = list(range(13))
                balls[start] = None
                partial = category_progress(key, Draw("navidad", tuple(balls)), {"00000"})
                self.assertEqual(partial["drawn"], stop - start - 1)
                self.assertFalse(partial["direct_match"])
                balls[start] = start
                ticket = f"{start:05d}"
                full = category_progress(key, Draw("navidad", tuple(balls)), {ticket})
                self.assertTrue(full["direct_match"])
                self.assertIn(ticket, full["winning_numbers"])
                self.assertEqual(full["drawn"], full["total"])

    def test_direct_match_only(self):
        draw = Draw("navidad", (12345,) + (None,) * 12)
        self.assertFalse(category_progress("primero", draw, {"12344", "99345"})["direct_match"])
        self.assertEqual(category_progress("quintos", draw, set())["total"], 8)
        self.assertEqual(category_progress("cuartos", draw, set())["total"], 2)
        with self.assertRaises(ValueError):
            category_progress("tercero", Draw("nino", (None,) * 26), set())

    def test_navidad(self):
        draw = Draw("navidad", (12345, 80321, 53620) + (None,) * 10, (11145,))
        self.assertFalse(draw.complete)
        self.assertEqual(draw.prize(12345), 400000)
        self.assertEqual(draw.prize(12344), 2100)
        self.assertEqual(draw.prize(11145), 220)
        self.assertEqual(draw.prize(53621), 1160)
        self.assertEqual(draw.prize(55555), 20)
        self.assertEqual(draw.prize(55556), 0)

    def test_boundary(self):
        self.assertEqual(Draw("navidad", (0,) + (None,) * 12).prize(99999), 2000)

    def test_nino(self):
        draw = Draw("nino", (12345, 20000, 30000, 8001) + (None,) * 22)
        self.assertEqual(draw.prize(20001), 710)
        self.assertEqual(draw.prize(18001), 350)
        self.assertEqual(draw.prize(11345), 220)
        self.assertEqual(str(participation(2.5, 610)), "76.25")

    def test_validation(self):
        data = 'var pedrea = [0, 10]; var pedreaActualizacion = "2026-12-22T10:00:00";'
        self.assertEqual(parse_file("pedrea", data, 2026), (0, 10))
        for bad in ("blocked", data.replace("2026", "2025"), data.replace("10]", "-1]")):
            with self.assertRaises(ValueError):
                parse_file("pedrea", bad, 2026)
        with self.assertRaises(ValueError):
            Draw("navidad", (1,) * 13)
