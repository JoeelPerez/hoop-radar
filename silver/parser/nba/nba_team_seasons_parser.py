import json

from common.events.event import Event
from common.id_mappers.nba_id_mapper import NbaIdMapper
from deserialization.parser.error.event_parse_error import EventParseError
from model.team_season import TeamSeason
from silver.parser.interfaces.team_seasons_parser import TeamSeasonsParser


class NbaTeamSeasonsParser(TeamSeasonsParser):

    _PARAMETERS_JSON_KEY = "parameters"
    _SEASON_PARAMETER_JSON_KEY = "SeasonYear"
    _RESULT_SETS_JSON_KEY = "resultSets"
    _RESULT_SET_NAME_JSON_KEY = "name"
    _HEADERS_JSON_KEY = "headers"
    _ROWS_JSON_KEY = "rowSet"
    _STANDINGS_RESULT_SET_NAME = "Standings"
    _TEAM_ID_HEADER = "TeamID"
    _TEAM_CITY_HEADER = "TeamCity"
    _TEAM_NICKNAME_HEADER = "TeamName"
    _ID_MAPPER = NbaIdMapper()

    def parse_event(self, event: Event) -> list[TeamSeason]:
        try:
            payload = json.loads(event.event_string)
            season_end_year = int(event.get_event_params()["season"])
            self._ensure_standings_belong_to_season(payload, season_end_year)
            standings = self._find_standings(payload)
            headers = standings[self._HEADERS_JSON_KEY]
            team_id_position = headers.index(self._TEAM_ID_HEADER)
            city_position = headers.index(self._TEAM_CITY_HEADER)
            nickname_position = headers.index(self._TEAM_NICKNAME_HEADER)
            return [self._build_team_season(
                team_id=self._ID_MAPPER.get_generic_team_id(self._parse_team_id(row[team_id_position], position)),
                season_end_year=season_end_year,
                name=f"{row[city_position]} {row[nickname_position]}",
                city=row[city_position]) for position, row in enumerate(standings[self._ROWS_JSON_KEY])]
        except (ValueError, KeyError, TypeError, IndexError) as error:
            raise EventParseError(event, repr(error)) from error

    def _ensure_standings_belong_to_season(self, payload: dict, season_end_year: int) -> None:
        season_of_payload = payload[self._PARAMETERS_JSON_KEY][self._SEASON_PARAMETER_JSON_KEY]
        season_of_event = self._get_season_name(season_end_year)
        if season_of_payload != season_of_event:
            raise ValueError(f"the standings are of the season {season_of_payload!r}, not {season_of_event!r}.")

    def _get_season_name(self, season_end_year: int) -> str:
        return f"{season_end_year - 1}-{season_end_year % 100:02d}"

    def _find_standings(self, payload: dict) -> dict:
        for result_set in payload[self._RESULT_SETS_JSON_KEY]:
            if result_set[self._RESULT_SET_NAME_JSON_KEY] == self._STANDINGS_RESULT_SET_NAME:
                return result_set
        raise ValueError(f"there is no {self._STANDINGS_RESULT_SET_NAME!r} result set.")

    def _parse_team_id(self, team_id, position: int) -> int:
        if not isinstance(team_id, int) or isinstance(team_id, bool) or team_id <= 0:
            raise ValueError(f"team #{position} has no valid id: {team_id!r}.")
        return team_id
