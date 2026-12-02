import json

from common.country.country_name_iso3_converter import CountryNameToIso3Converter
from common.events.event import Event
from common.id_mappers.nba_id_mapper import NbaIdMapper
from deserialization.parser.error.event_parse_error import EventParseError
from deserialization.parser.interfaces.team_info_parser import TeamInfoParser
from model.team import Team


class NbaTeamInfoParser(TeamInfoParser):

    _RESULT_SETS_JSON_KEY = "resultSets"
    _RESULT_SET_NAME_JSON_KEY = "name"
    _HEADERS_JSON_KEY = "headers"
    _ROWS_JSON_KEY = "rowSet"
    _BACKGROUND_RESULT_SET_NAME = "TeamBackground"
    _FIRST_TEAM_ID = 1610612737
    _LAST_TEAM_ID = 1610612766
    _CANADIAN_TEAM_IDS = (1610612761,)
    _ID_MAPPER = NbaIdMapper()
    _COUNTRY_CONVERTER = CountryNameToIso3Converter()

    def parse_event(self, event: Event) -> Team:
        try:
            payload = json.loads(event.event_string)
            background = self._read_background(payload)
            team_id = background["TEAM_ID"]
            self._ensure_information_belongs_to_team(team_id, event.get_event_params()["team_id"])
            return self._build_team(
                team_id=self._ID_MAPPER.get_generic_team_id(team_id),
                name=f"{background['CITY']} {background['NICKNAME']}",
                short_name=background["NICKNAME"],
                abbreviation=background["ABBREVIATION"],
                city=background["CITY"],
                country=self._COUNTRY_CONVERTER.get_iso3_from_name(self._get_country_name(team_id)),
                snapshot_date=self._get_snapshot_date(event),
                founded_year=background["YEARFOUNDED"],
                arena_name=self._text_or_none(background["ARENA"]),
                arena_capacity=self._number_or_none(background["ARENACAPACITY"]),
                owner=self._text_or_none(background["OWNER"]),
                general_manager=self._text_or_none(background["GENERALMANAGER"]),
                head_coach=self._text_or_none(background["HEADCOACH"]),
                development_league_affiliation=self._text_or_none(background["DLEAGUEAFFILIATION"]))
        except (ValueError, KeyError, TypeError, IndexError) as error:
            raise EventParseError(event, repr(error)) from error

    def _read_background(self, payload: dict) -> dict:
        for result_set in payload[self._RESULT_SETS_JSON_KEY]:
            if result_set[self._RESULT_SET_NAME_JSON_KEY] == self._BACKGROUND_RESULT_SET_NAME:
                headers = result_set[self._HEADERS_JSON_KEY]
                return dict(zip(headers, result_set[self._ROWS_JSON_KEY][0]))
        raise ValueError(f"there is no {self._BACKGROUND_RESULT_SET_NAME!r} result set.")

    def _get_country_name(self, team_id: int) -> str:
        if not self._FIRST_TEAM_ID <= team_id <= self._LAST_TEAM_ID:
            raise ValueError(f"unknown NBA team: {team_id!r}.")
        return "Canada" if team_id in self._CANADIAN_TEAM_IDS else "United States"

    def _number_or_none(self, number) -> int | None:
        return int(number) if number not in (None, "") else None
