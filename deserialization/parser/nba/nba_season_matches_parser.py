import json

from common.events.event import Event
from common.id_mappers.nba_id_mapper import NbaIdMapper
from deserialization.parser.error.event_parse_error import EventParseError
from deserialization.parser.interfaces.season_matches_parser import SeasonMatchesParser
from model.id.match_id import MatchId


class NbaSeasonMatchesParser(SeasonMatchesParser):

    _SCHEDULE_JSON_KEY = "leagueSchedule"
    _GAME_DATES_JSON_KEY = "gameDates"
    _GAMES_JSON_KEY = "games"
    _GAME_ID_JSON_KEY = "gameId"
    _GAME_STATUS_JSON_KEY = "gameStatus"
    _FINISHED_GAME_STATUS = 3
    _OFFICIAL_MATCH_PREFIXES = ("002", "004", "005", "006")
    _ID_MAPPER = NbaIdMapper()

    def parse_event(self, event: Event) -> list[MatchId]:
        try:
            payload = json.loads(event.event_string)
            season_end_year = int(event.get_event_params()["season"])
            match_ids = []
            for game_date in payload[self._SCHEDULE_JSON_KEY][self._GAME_DATES_JSON_KEY]:
                for game in game_date[self._GAMES_JSON_KEY]:
                    match_id = self._get_match_id(game[self._GAME_ID_JSON_KEY], season_end_year)
                    if self._is_official_match(match_id) and game[self._GAME_STATUS_JSON_KEY] == self._FINISHED_GAME_STATUS:
                        match_ids.append(match_id)
            return match_ids
        except (ValueError, KeyError, TypeError, IndexError) as error:
            raise EventParseError(event, repr(error)) from error

    def _get_match_id(self, game_id, season_end_year: int) -> MatchId:
        match_id = self._ID_MAPPER.get_generic_match_id(game_id)
        if match_id.season_end_year != season_end_year:
            raise ValueError(f"the game {game_id!r} is not of the season {season_end_year}.")
        return match_id

    def _is_official_match(self, match_id: MatchId) -> bool:
        return match_id.match_number[:3] in self._OFFICIAL_MATCH_PREFIXES
