import json

from common.events.event import Event
from common.id_mappers.nba_id_mapper import NbaIdMapper
from deserialization.parser.error.event_parse_error import EventParseError
from deserialization.parser.interfaces.match_stats_parser import MatchStatsParser
from model.id.match_id import MatchId
from model.id.team_id import TeamId
from model.position import Position
from model.stats.match_stats import MatchStats
from model.stats.player_match_stats import PlayerMatchStats
from model.stats.stat_line import StatLine
from model.stats.team_match_stats import TeamMatchStats


class NbaMatchStatsParser(MatchStatsParser):

    _BOX_SCORE_JSON_KEY = "boxScoreTraditional"
    _POSITIONS = {"F": Position.FORWARD, "G": Position.GUARD, "C": Position.CENTER}
    _MINUTES_SEPARATOR = ":"
    _SECONDS_PER_MINUTE = 60
    _ID_MAPPER = NbaIdMapper()

    def parse_event(self, event: Event) -> MatchStats:
        try:
            box_score = json.loads(event.event_string)[self._BOX_SCORE_JSON_KEY]
            game_id = box_score["gameId"]
            self._ensure_statistics_belong_to_match(game_id, event.get_event_params()["game_code"])
            match_id = self._ID_MAPPER.get_generic_match_id(game_id)
            teams = ((box_score["homeTeam"], True), (box_score["awayTeam"], False))
            return self._build_match_stats(
                match_id=match_id,
                team_stats=tuple(self._parse_team_stats(match_id, team, is_home) for team, is_home in teams),
                player_stats=tuple(
                    self._parse_player_stats(match_id, self._ID_MAPPER.get_generic_team_id(team["teamId"]), player)
                    for team, _ in teams for player in team["players"]))
        except (ValueError, KeyError, TypeError, IndexError) as error:
            raise EventParseError(event, repr(error)) from error

    def _parse_team_stats(self, match_id: MatchId, team: dict, is_home: bool) -> TeamMatchStats:
        statistics = team["statistics"]
        return self._build_team_match_stats(
            match_id=match_id,
            team_id=self._ID_MAPPER.get_generic_team_id(team["teamId"]),
            is_home=is_home,
            stat_line=self._build_stat_line(statistics),
            seconds_played=self._get_seconds(statistics["minutes"]))

    def _parse_player_stats(self, match_id: MatchId, team_id: TeamId, player: dict) -> PlayerMatchStats:
        position = player["position"]
        comment = player["comment"]
        jersey_number = player["jerseyNum"]
        statistics = player["statistics"]
        seconds_played = self._get_seconds(statistics["minutes"])
        played = seconds_played > 0
        return self._build_player_match_stats(
            match_id=match_id,
            player_id=self._ID_MAPPER.get_generic_player_id(player["personId"]),
            team_id=team_id,
            played=played,
            started=bool(position),
            stat_line=self._build_stat_line(statistics) if played else StatLine(),
            seconds_played=seconds_played if played else None,
            reason=None if played else self._text_or_none(comment),
            position=self._POSITIONS[position] if position else None,
            jersey_number=self._text_or_none(jersey_number),
            plus_minus=self._to_whole_number(statistics["plusMinusPoints"]) if played else None)

    def _build_stat_line(self, statistics: dict) -> StatLine:
        field_goals_made = statistics["fieldGoalsMade"]
        field_goals_attempted = statistics["fieldGoalsAttempted"]
        three_points_made = statistics["threePointersMade"]
        three_points_attempted = statistics["threePointersAttempted"]
        two_points_made = field_goals_made - three_points_made
        two_points_attempted = field_goals_attempted - three_points_attempted
        return StatLine(
            points=statistics["points"],
            field_goals_made=field_goals_made,
            field_goals_attempted=field_goals_attempted,
            field_goals_percentage=self._source_percentage_or_none(
                statistics["fieldGoalsPercentage"], field_goals_attempted),
            two_points_made=two_points_made,
            two_points_attempted=two_points_attempted,
            two_points_percentage=self._calculate_percentage_or_none(two_points_made, two_points_attempted),
            three_points_made=three_points_made,
            three_points_attempted=three_points_attempted,
            three_points_percentage=self._source_percentage_or_none(
                statistics["threePointersPercentage"], three_points_attempted),
            free_throws_made=statistics["freeThrowsMade"],
            free_throws_attempted=statistics["freeThrowsAttempted"],
            free_throws_percentage=self._source_percentage_or_none(
                statistics["freeThrowsPercentage"], statistics["freeThrowsAttempted"]),
            offensive_rebounds=statistics["reboundsOffensive"],
            defensive_rebounds=statistics["reboundsDefensive"],
            rebounds=statistics["reboundsTotal"],
            assists=statistics["assists"],
            steals=statistics["steals"],
            blocks=statistics["blocks"],
            turnovers=statistics["turnovers"],
            personal_fouls=statistics["foulsPersonal"])

    def _get_seconds(self, minutes_text: str) -> int:
        if minutes_text == "":
            return 0
        minutes, seconds = (int(part) for part in minutes_text.split(self._MINUTES_SEPARATOR))
        return minutes * self._SECONDS_PER_MINUTE + seconds

    def _source_percentage_or_none(self, percentage: float, attempted: int) -> float | None:
        return percentage if attempted > 0 else None
