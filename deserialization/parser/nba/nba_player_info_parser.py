import json
from datetime import date, datetime

from common.country.country_name_iso3_converter import CountryNameToIso3Converter
from common.events.event import Event
from common.id_mappers.nba_id_mapper import NbaIdMapper
from deserialization.parser.error.event_parse_error import EventParseError
from deserialization.parser.interfaces.player_info_parser import PlayerInfoParser
from model.id.team_id import TeamId
from model.player import Player
from model.position import Position


class NbaPlayerInfoParser(PlayerInfoParser):

    _RESULT_SETS_JSON_KEY = "resultSets"
    _RESULT_SET_NAME_JSON_KEY = "name"
    _HEADERS_JSON_KEY = "headers"
    _ROWS_JSON_KEY = "rowSet"
    _INFORMATION_RESULT_SET_NAME = "CommonPlayerInfo"
    _POSITIONS_SEPARATOR = "-"
    _NO_TEAM_ID = 0
    _UNDRAFTED = "Undrafted"
    _ROSTER_STATUS_IS_ACTIVE = {"Active": True, "Inactive": False}
    _CENTIMETERS_PER_INCH = 2.54
    _INCHES_PER_FOOT = 12
    _KILOGRAMS_PER_POUND = 0.45359237
    _DECIMALS = 2
    _ID_MAPPER = NbaIdMapper()
    _COUNTRY_CONVERTER = CountryNameToIso3Converter()

    def parse_event(self, event: Event) -> Player:
        try:
            payload = json.loads(event.event_string)
            information = self._read_information(payload)
            player_id = information["PERSON_ID"]
            self._ensure_information_belongs_to_player(player_id, event.get_event_params()["player_id"])
            position, secondary_position = self._get_positions(information["POSITION"])
            is_active = self._ROSTER_STATUS_IS_ACTIVE[information["ROSTERSTATUS"]]
            last_season = information["TO_YEAR"] + 1
            return self._build_player(
                player_id=self._ID_MAPPER.get_generic_player_id(player_id),
                first_name=information["FIRST_NAME"],
                last_name=information["LAST_NAME"],
                display_name=information["DISPLAY_FIRST_LAST"],
                birth_date=self._get_birth_date(information["BIRTHDATE"]),
                birth_country=self._COUNTRY_CONVERTER.get_iso3_from_name(information["COUNTRY"]),
                snapshot_date=self._get_snapshot_date(event),
                height_centimeters=self._get_height_centimeters(information["HEIGHT"]),
                weight_kilograms=self._get_weight_kilograms(information["WEIGHT"]),
                position=position,
                secondary_position=secondary_position,
                current_team_id=self._get_current_team_id(information["TEAM_ID"]),
                is_active=is_active,
                school=self._text_or_none(information["SCHOOL"]),
                draft_year=self._draft_number_or_none(information["DRAFT_YEAR"]),
                draft_round=self._draft_number_or_none(information["DRAFT_ROUND"]),
                draft_pick=self._draft_number_or_none(information["DRAFT_NUMBER"]),
                first_season=information["FROM_YEAR"] + 1,
                last_season=None if is_active else last_season)
        except (ValueError, KeyError, TypeError, IndexError) as error:
            raise EventParseError(event, repr(error)) from error

    def _read_information(self, payload: dict) -> dict:
        for result_set in payload[self._RESULT_SETS_JSON_KEY]:
            if result_set[self._RESULT_SET_NAME_JSON_KEY] == self._INFORMATION_RESULT_SET_NAME:
                headers = result_set[self._HEADERS_JSON_KEY]
                return dict(zip(headers, result_set[self._ROWS_JSON_KEY][0]))
        raise ValueError(f"there is no {self._INFORMATION_RESULT_SET_NAME!r} result set.")

    def _get_birth_date(self, birth_timestamp: str) -> date:
        return datetime.fromisoformat(birth_timestamp).date()

    def _get_height_centimeters(self, height: str) -> float:
        feet, inches = (int(part) for part in height.split("-"))
        return round((feet * self._INCHES_PER_FOOT + inches) * self._CENTIMETERS_PER_INCH, self._DECIMALS)

    def _get_weight_kilograms(self, weight: str | None) -> float | None:
        return round(int(weight) * self._KILOGRAMS_PER_POUND, self._DECIMALS) if weight else None

    def _get_positions(self, positions: str) -> tuple[Position, Position | None]:
        names = positions.split(self._POSITIONS_SEPARATOR)
        if len(names) > 2:
            raise ValueError(f"there are more than two positions in {positions!r}.")
        parsed_positions = [Position[name.upper()] for name in names]
        return parsed_positions[0], parsed_positions[1] if len(parsed_positions) == 2 else None

    def _get_current_team_id(self, team_id: int) -> TeamId | None:
        return None if team_id == self._NO_TEAM_ID else self._ID_MAPPER.get_generic_team_id(team_id)

    def _draft_number_or_none(self, draft_value: str) -> int | None:
        return None if draft_value == self._UNDRAFTED else int(draft_value)
