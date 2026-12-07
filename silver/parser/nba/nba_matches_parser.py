import json
from datetime import date, datetime, timezone

from common.events.event import Event
from common.id_mappers.nba_id_mapper import NbaIdMapper
from deserialization.parser.error.event_parse_error import EventParseError
from model.id.match_id import MatchId
from model.id.team_id import TeamId
from model.match import Match
from model.phase import Phase
from silver.parser.interfaces.matches_parser import MatchesParser


class NbaMatchesParser(MatchesParser):

    _SCHEDULE_JSON_KEY = "leagueSchedule"
    _GAME_DATES_JSON_KEY = "gameDates"
    _GAMES_JSON_KEY = "games"
    _GAME_ID_JSON_KEY = "gameId"
    _GAME_STATUS_JSON_KEY = "gameStatus"
    _FINISHED_GAME_STATUS = 3
    _EAST_COAST_DATE_JSON_KEY = "gameDateEst"
    _UTC_DATE_TIME_JSON_KEY = "gameDateTimeUTC"
    _LABEL_JSON_KEY = "gameLabel"
    _NEUTRAL_VENUE_JSON_KEY = "isNeutral"
    _ARENA_NAME_JSON_KEY = "arenaName"
    _ARENA_CITY_JSON_KEY = "arenaCity"
    _HOME_TEAM_JSON_KEY = "homeTeam"
    _AWAY_TEAM_JSON_KEY = "awayTeam"
    _TEAM_ID_JSON_KEY = "teamId"
    _SCORE_JSON_KEY = "score"
    _DATE_TIME_SEPARATOR = "T"
    _UTC_DATE_TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
    _PHASE_PREFIX_LENGTH = 3
    _PHASES = {"002": Phase.REGULAR_SEASON, "004": Phase.PLAYOFFS, "005": Phase.PLAY_IN, "006": Phase.CUP_FINAL}
    _ID_MAPPER = NbaIdMapper()

    def parse_event(self, event: Event) -> list[Match]:
        try:
            payload = json.loads(event.event_string)
            season_end_year = int(event.get_event_params()["season"])
            matches = []
            for game_date in payload[self._SCHEDULE_JSON_KEY][self._GAME_DATES_JSON_KEY]:
                for game in game_date[self._GAMES_JSON_KEY]:
                    match_id = self._get_match_id(game[self._GAME_ID_JSON_KEY], season_end_year)
                    if self._is_official_match(match_id) and game[self._GAME_STATUS_JSON_KEY] == self._FINISHED_GAME_STATUS:
                        matches.append(self._parse_match(game, match_id))
            return matches
        except (ValueError, KeyError, TypeError, IndexError) as error:
            raise EventParseError(event, repr(error)) from error

    def _parse_match(self, game: dict, match_id: MatchId) -> Match:
        home_team = game[self._HOME_TEAM_JSON_KEY]
        away_team = game[self._AWAY_TEAM_JSON_KEY]
        return self._build_match(
            match_id=match_id,
            phase=self._PHASES[self._get_phase_prefix(match_id)],
            match_date=self._get_east_coast_date(game[self._EAST_COAST_DATE_JSON_KEY]),
            home_team_id=self._get_team_id(home_team[self._TEAM_ID_JSON_KEY], match_id),
            away_team_id=self._get_team_id(away_team[self._TEAM_ID_JSON_KEY], match_id),
            home_score=home_team[self._SCORE_JSON_KEY],
            away_score=away_team[self._SCORE_JSON_KEY],
            round_label=self._text_or_none(game[self._LABEL_JSON_KEY]),
            utc_tipoff_instant=self._get_utc_instant(game[self._UTC_DATE_TIME_JSON_KEY]),
            is_neutral_venue=game[self._NEUTRAL_VENUE_JSON_KEY],
            arena_name=self._text_or_none(game[self._ARENA_NAME_JSON_KEY]),
            arena_city=self._text_or_none(game[self._ARENA_CITY_JSON_KEY]))

    def _get_match_id(self, game_id, season_end_year: int) -> MatchId:
        match_id = self._ID_MAPPER.get_generic_match_id(game_id)
        if match_id.season_end_year != season_end_year:
            raise ValueError(f"the game {game_id!r} is not of the season {season_end_year}.")
        return match_id

    def _get_phase_prefix(self, match_id: MatchId) -> str:
        return match_id.match_number[:self._PHASE_PREFIX_LENGTH]

    def _is_official_match(self, match_id: MatchId) -> bool:
        return self._get_phase_prefix(match_id) in self._PHASES

    def _get_team_id(self, team_id, match_id: MatchId) -> TeamId:
        if not isinstance(team_id, int) or isinstance(team_id, bool) or team_id <= 0:
            raise ValueError(f"the game {match_id.match_number!r} has no valid team id: {team_id!r}.")
        return self._ID_MAPPER.get_generic_team_id(team_id)

    def _get_east_coast_date(self, date_time_text: str) -> date:
        return date.fromisoformat(date_time_text.split(self._DATE_TIME_SEPARATOR)[0])

    def _get_utc_instant(self, date_time_text: str) -> datetime:
        return datetime.strptime(date_time_text, self._UTC_DATE_TIME_FORMAT).replace(tzinfo=timezone.utc)
