import unittest
from dataclasses import FrozenInstanceError, fields
from datetime import date

from model.id.player_id import PlayerId
from model.id.team_id import TeamId
from model.membership_basis import MembershipBasis
from model.team_season_player import TeamSeasonPlayer

TEAM_ID = TeamId("euroleague", "ASV")
PLAYER_ID = PlayerId("euroleague", "002100")
REQUIRED_FIELDS = ("team_id", "player_id", "season_end_year", "membership_basis")
OPTIONAL_FIELDS = ("start_date", "end_date", "is_active")


def build(**overrides):
    values = dict(team_id=TEAM_ID, player_id=PLAYER_ID, season_end_year=2026, membership_basis=MembershipBasis.ROSTER)
    return TeamSeasonPlayer(**{**values, **overrides})


class TestTeamSeasonPlayer(unittest.TestCase):

    def test_has_exactly_the_agreed_fields_in_order(self):
        self.assertEqual(REQUIRED_FIELDS + OPTIONAL_FIELDS, tuple(field.name for field in fields(TeamSeasonPlayer)))

    def test_keeps_the_required_values(self):
        membership = build()

        self.assertEqual(TEAM_ID, membership.team_id)
        self.assertEqual(PLAYER_ID, membership.player_id)
        self.assertEqual(2026, membership.season_end_year)
        self.assertIs(MembershipBasis.ROSTER, membership.membership_basis)

    def test_keeps_the_optional_values(self):
        membership = build(start_date=date(2025, 9, 15), end_date=date(2026, 1, 5), is_active=False)

        self.assertEqual(date(2025, 9, 15), membership.start_date)
        self.assertEqual(date(2026, 1, 5), membership.end_date)
        self.assertIs(False, membership.is_active)

    def test_the_optional_values_are_unknown_by_default(self):
        membership = build(membership_basis=MembershipBasis.GAME_LOG)

        for name in OPTIONAL_FIELDS:
            with self.subTest(name=name):
                self.assertIsNone(getattr(membership, name))

    def test_every_required_value_is_required(self):
        for name in REQUIRED_FIELDS:
            values = dict(team_id=TEAM_ID, player_id=PLAYER_ID, season_end_year=2026,
                          membership_basis=MembershipBasis.GAME_LOG)
            del values[name]
            with self.subTest(name=name):
                with self.assertRaises(TypeError):
                    TeamSeasonPlayer(**values)

    def test_memberships_with_the_same_values_are_equal_and_share_hash(self):
        self.assertEqual(build(is_active=True), build(is_active=True))
        self.assertEqual(hash(build(is_active=True)), hash(build(is_active=True)))

    def test_memberships_differing_in_any_field_are_different(self):
        differences = dict(team_id=TeamId("euroleague", "ULK"), player_id=PlayerId("euroleague", "1"),
                           season_end_year=2025, membership_basis=MembershipBasis.GAME_LOG,
                           start_date=date(2025, 1, 1), end_date=date(2026, 1, 1), is_active=True)
        for name, value in differences.items():
            with self.subTest(name=name):
                self.assertNotEqual(build(), build(**{name: value}))

    def test_is_immutable(self):
        with self.assertRaises(FrozenInstanceError):
            build().is_active = True


if __name__ == "__main__":
    unittest.main()
