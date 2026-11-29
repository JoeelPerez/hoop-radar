import json

from common.events.event import Event
from common.id_mappers.nba_id_mapper import NbaIdMapper
from deserialization.parser.error.event_parse_error import EventParseError
from deserialization.parser.interfaces.team_players_parser import TeamPlayersParser
from model.id.match_id import MatchId
from model.id.player_id import PlayerId


class NbaTeamPlayersParser(TeamPlayersParser):

    _RESULT_SETS_JSON_KEY = "resultSets"
    _RESULT_SET_NAME_JSON_KEY = "name"
    _HEADERS_JSON_KEY = "headers"
    _ROWS_JSON_KEY = "rowSet"
    _GAME_LOGS_RESULT_SET_NAME = "PlayerGameLogs"
    _PLAYER_ID_HEADER = "PLAYER_ID"
    _TEAM_ID_HEADER = "TEAM_ID"
    _GAME_ID_HEADER = "GAME_ID"
    _OFFICIAL_MATCH_PREFIXES = ("002", "004", "005", "006")
    _ID_MAPPER = NbaIdMapper()

    def parse_event(self, event: Event) -> list[PlayerId]:
        try:
            payload = json.loads(event.event_string)
            game_logs = self._find_game_logs(payload)
            headers = game_logs[self._HEADERS_JSON_KEY]
            player_id_index = headers.index(self._PLAYER_ID_HEADER)
            team_id_index = headers.index(self._TEAM_ID_HEADER)
            game_id_index = headers.index(self._GAME_ID_HEADER)
            team_code = event.get_event_params()["team_id"]
            season_end_year = int(event.get_event_params()["season"])
            player_ids = []
            for position, row in enumerate(game_logs[self._ROWS_JSON_KEY]):
                self._ensure_row_belongs_to_team(row[team_id_index], team_code, position)
                if self._is_official_match(self._get_match_id(row[game_id_index], season_end_year, position)):
                    player_ids.append(self._get_player_id(row[player_id_index], position))
            return list(dict.fromkeys(player_ids))
        except (ValueError, KeyError, TypeError, IndexError) as error:
            raise EventParseError(event, repr(error)) from error

    def _find_game_logs(self, payload: dict) -> dict:
        for result_set in payload[self._RESULT_SETS_JSON_KEY]:
            if result_set[self._RESULT_SET_NAME_JSON_KEY] == self._GAME_LOGS_RESULT_SET_NAME:
                return result_set
        raise ValueError(f"there is no {self._GAME_LOGS_RESULT_SET_NAME!r} result set.")

    def _ensure_row_belongs_to_team(self, team_id, team_code: str, position: int) -> None:
        if str(team_id) != team_code:
            raise ValueError(f"row #{position} belongs to the team {team_id!r}, not to {team_code!r}.")

    def _get_match_id(self, game_id, season_end_year: int, position: int) -> MatchId:
        match_id = self._ID_MAPPER.get_generic_match_id(game_id)
        if match_id.season_end_year != season_end_year:
            raise ValueError(f"row #{position} is a game of another season: {game_id!r}.")
        return match_id

    def _get_player_id(self, player_id, position: int) -> PlayerId:
        if not isinstance(player_id, int) or isinstance(player_id, bool) or player_id <= 0:
            raise ValueError(f"row #{position} has no valid player id: {player_id!r}.")
        return self._ID_MAPPER.get_generic_player_id(player_id)

    def _is_official_match(self, match_id: MatchId) -> bool:
        return match_id.match_number[:3] in self._OFFICIAL_MATCH_PREFIXES