import unittest

from app.mojibake import repair_russian_mojibake


class RussianMojibakeTests(unittest.TestCase):
    def test_recovers_cp1251_as_latin1_example(self):
        self.assertEqual(
            repair_russian_mojibake("Ãðóïïà êðîâè"),
            "Группа крови"
        )

    def test_leaves_correct_russian_unchanged(self):
        self.assertIsNone(repair_russian_mojibake("Группа крови"))

    def test_leaves_english_unchanged(self):
        self.assertIsNone(repair_russian_mojibake("The Dark Side of the Moon"))


if __name__ == "__main__":
    unittest.main()
