import json

from common.config import EUROLEAGUE_SOURCE_IDENTIFIER
from common.events.event import Event
from common.id_mappers.euroleague_id_mapper import EuroleagueIdMapper
from common.names.euroleague_person_name_formatter import EuroleaguePersonNameFormatter
from deserialization.parser.error.event_parse_error import EventParseError
from deserialization.parser.interfaces.match_stats_parser import MatchStatsParser
from model.id.match_id import MatchId
from model.id.team_id import TeamId
from model.position import Position
from model.stats.match_stats import MatchStats
from model.stats.player_match_stats import PlayerMatchStats
from model.stats.stat_line import StatLine
from model.stats.team_match_stats import TeamMatchStats


class EuroleagueMatchStatsParser(MatchStatsParser):

    _HOME_SIDE_JSON_KEY = "local"
    _AWAY_SIDE_JSON_KEY = "road"
    _ID_MAPPER = EuroleagueIdMapper()
    _NAME_FORMATTER = EuroleaguePersonNameFormatter()

    def parse_event(self, event: Event) -> MatchStats:
        try:
            payload = json.loads(event.event_string)
            event_params = event.get_event_params()
            season_end_year = int(event_params["season"])
            match_id = MatchId(EUROLEAGUE_SOURCE_IDENTIFIER, season_end_year, str(int(event_params["game_code"])))
            sides = ((payload[self._HOME_SIDE_JSON_KEY], True), (payload[self._AWAY_SIDE_JSON_KEY], False))
            team_ids = [self._get_team_id(side, season_end_year) for side, _ in sides]
            return self._build_match_stats(
                match_id=match_id,
                team_stats=tuple(self._parse_team_stats(match_id, team_id, side, is_home)
                                 for (side, is_home), team_id in zip(sides, team_ids)),
                player_stats=tuple(self._parse_player_stats(match_id, team_id, entry)
                                   for (side, _), team_id in zip(sides, team_ids) for entry in side["players"]))
        except (ValueError, KeyError, TypeError, IndexError) as error:
            raise EventParseError(event, repr(error)) from error

    def _get_team_id(self, side: dict, season_end_year: int) -> TeamId:
        self._ensure_players_belong_to_season(side, season_end_year)
        club_codes = {entry["player"]["club"]["code"] for entry in side["players"]}
        if len(club_codes) != 1:
            raise ValueError(f"the players of a team belong to {len(club_codes)} clubs: {sorted(club_codes)!r}.")
        return self._ID_MAPPER.get_generic_team_id(club_codes.pop())

    def _ensure_players_belong_to_season(self, side: dict, season_end_year: int) -> None:
        expected_season_code = f"{self._ID_MAPPER.COMPETITION_CODE}{season_end_year - 1}"
        for entry in side["players"]:
            season_code = entry["player"]["season"]["code"]
            if season_code != expected_season_code:
                raise ValueError(f"a player belongs to the season {season_code!r}, not to {expected_season_code!r}.")

    def _parse_team_stats(self, match_id: MatchId, team_id: TeamId, side: dict, is_home: bool) -> TeamMatchStats:
        total = side["total"]
        unassigned = side["team"]
        coach = side["coach"]
        return self._build_team_match_stats(
            match_id=match_id,
            team_id=team_id,
            is_home=is_home,
            stat_line=self._build_stat_line(total),
            seconds_played=self._to_whole_number(total["timePlayed"]),
            coach_code=self._text_or_none(coach["code"]),
            coach_name=self._get_coach_name(coach["name"]),
            unassigned_offensive_rebounds=self._to_whole_number(unassigned["offensiveRebounds"]),
            unassigned_defensive_rebounds=self._to_whole_number(unassigned["defensiveRebounds"]),
            unassigned_rebounds=self._to_whole_number(unassigned["totalRebounds"]),
            unassigned_turnovers=self._to_whole_number(unassigned["turnovers"]))

    def _get_coach_name(self, surname_and_given_name: str) -> str | None:
        return self._NAME_FORMATTER.get_full_name(surname_and_given_name) if surname_and_given_name else None

    def _parse_player_stats(self, match_id: MatchId, team_id: TeamId, entry: dict) -> PlayerMatchStats:
        person_entry = entry["player"]
        statistics = entry["stats"]
        seconds_played = self._to_whole_number(statistics["timePlayed"])
        played = seconds_played > 0
        return self._build_player_match_stats(
            match_id=match_id,
            player_id=self._ID_MAPPER.get_generic_player_id(person_entry["person"]["code"]),
            team_id=team_id,
            played=played,
            started=statistics["startFive"],
            stat_line=self._build_stat_line(statistics) if played else StatLine(),
            seconds_played=seconds_played if played else None,
            position=Position[person_entry["positionName"].upper()],
            jersey_number=self._text_or_none(person_entry["dorsal"]),
            plus_minus=self._to_whole_number(statistics["plusMinus"]) if played else None)

    def _build_stat_line(self, statistics: dict) -> StatLine:
        field_goals_made = self._to_whole_number(statistics["fieldGoalsMadeTotal"])
        field_goals_attempted = self._to_whole_number(statistics["fieldGoalsAttemptedTotal"])
        two_points_made = self._to_whole_number(statistics["fieldGoalsMade2"])
        two_points_attempted = self._to_whole_number(statistics["fieldGoalsAttempted2"])
        three_points_made = self._to_whole_number(statistics["fieldGoalsMade3"])
        three_points_attempted = self._to_whole_number(statistics["fieldGoalsAttempted3"])
        free_throws_made = self._to_whole_number(statistics["freeThrowsMade"])
        free_throws_attempted = self._to_whole_number(statistics["freeThrowsAttempted"])
        return StatLine(
            points=self._to_whole_number(statistics["points"]),
            field_goals_made=field_goals_made,
            field_goals_attempted=field_goals_attempted,
            field_goals_percentage=self._calculate_percentage_or_none(field_goals_made, field_goals_attempted),
            two_points_made=two_points_made,
            two_points_attempted=two_points_attempted,
            two_points_percentage=self._calculate_percentage_or_none(two_points_made, two_points_attempted),
            three_points_made=three_points_made,
            three_points_attempted=three_points_attempted,
            three_points_percentage=self._calculate_percentage_or_none(three_points_made, three_points_attempted),
            free_throws_made=free_throws_made,
            free_throws_attempted=free_throws_attempted,
            free_throws_percentage=self._calculate_percentage_or_none(free_throws_made, free_throws_attempted),
            offensive_rebounds=self._to_whole_number(statistics["offensiveRebounds"]),
            defensive_rebounds=self._to_whole_number(statistics["defensiveRebounds"]),
            rebounds=self._to_whole_number(statistics["totalRebounds"]),
            assists=self._to_whole_number(statistics["assistances"]),
            steals=self._to_whole_number(statistics["steals"]),
            blocks=self._to_whole_number(statistics["blocksFavour"]),
            turnovers=self._to_whole_number(statistics["turnovers"]),
            personal_fouls=self._to_whole_number(statistics["foulsCommited"]),
            valuation=self._to_whole_number(statistics["valuation"]),
            blocks_against=self._to_whole_number(statistics["blocksAgainst"]),
            fouls_received=self._to_whole_number(statistics["foulsReceived"]))
