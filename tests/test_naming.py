import unittest

from xbox_core import clean_game_name


class CleanGameNameTests(unittest.TestCase):
    def test_removes_axekin_and_extra_spaces(self) -> None:
        self.assertEqual(
            clean_game_name("Harry Potter for Kinect  (axekin.com)"),
            "Harry Potter for Kinect",
        )

    def test_removes_axekin_case_insensitively(self) -> None:
        self.assertEqual(clean_game_name("Game (AXEKIN.COM)"), "Game")

    def test_keeps_normal_name(self) -> None:
        self.assertEqual(clean_game_name("Forza Horizon"), "Forza Horizon")

    def test_collapses_whitespace(self) -> None:
        self.assertEqual(clean_game_name("  Call   of   Duty  "), "Call of Duty")

    def test_replaces_illegal_characters(self) -> None:
        self.assertEqual(
            clean_game_name('Game: Special <Edition>?'),
            "Game- Special -Edition--",
        )

    def test_strips_trailing_dot_and_space(self) -> None:
        self.assertEqual(clean_game_name("Game. "), "Game")

    def test_falls_back_when_empty(self) -> None:
        self.assertEqual(clean_game_name("   "), "XboxGame")
        self.assertEqual(clean_game_name("(axekin.com)"), "XboxGame")


if __name__ == "__main__":
    unittest.main()
