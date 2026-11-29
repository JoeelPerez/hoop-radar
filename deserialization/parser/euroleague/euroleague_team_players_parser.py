import json
from typing import Any

from common.events.event import Event
from common.id_mappers.euroleague_id_mapper import EuroleagueIdMapper
from deserialization.parser.error.event_parse_error import EventParseError
from deserialization.parser.interfaces.team_players_parser import TeamPlayersParser
from model.id.player_id import PlayerId


class EuroleagueTeamPlayersParser(TeamPlayersParser):

    _PLAYER_ENTRY_TYPE = "J"
    _ENTRY_TYPE_JSON_KEY = "type"
    _PERSON_JSON_KEY = "person"
    _PLAYER_CODE_JSON_KEY = "code"
    _ID_MAPPER = EuroleagueIdMapper()

    def parse_event(self, event: Event) -> list[PlayerId]:
        try:
            entries = self._parse_entries(event)
            return [self._ID_MAPPER.get_generic_player_id(self._parse_player_code(entry, position))
                    for position, entry in enumerate(entries) if self._is_player(entry)]
        except (ValueError, KeyError, TypeError) as error:
            raise EventParseError(event, repr(error)) from error

    def _is_player(self, entry) -> Any:
        return entry[self._ENTRY_TYPE_JSON_KEY] == self._PLAYER_ENTRY_TYPE

    def _parse_entries(self, event: Event) -> list:
        entries = json.loads(event.event_string)
        if not isinstance(entries, list):
            raise ValueError(f"expected a list of entries, got {type(entries).__name__}.")
        return entries

    def _parse_player_code(self, entry: dict, position: int) -> str:
        player_code = entry[self._PERSON_JSON_KEY][self._PLAYER_CODE_JSON_KEY]
        if not isinstance(player_code, str) or not player_code.strip():
            raise ValueError(f"entry #{position} has no valid player code: {player_code!r}.")
        return player_code.strip()
