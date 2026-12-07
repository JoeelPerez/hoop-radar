import json

from common.events.event import Event
from common.id_mappers.euroleague_id_mapper import EuroleagueIdMapper
from common.names.euroleague_city_name_formatter import EuroleagueCityNameFormatter
from deserialization.parser.error.event_parse_error import EventParseError
from model.team_season import TeamSeason
from silver.parser.interfaces.team_seasons_parser import TeamSeasonsParser


class EuroleagueTeamSeasonsParser(TeamSeasonsParser):

    _TEAMS_JSON_KEY = "data"
    _TOTAL_JSON_KEY = "total"
    _TEAM_CODE_JSON_KEY = "code"
    _TEAM_NAME_JSON_KEY = "name"
    _TEAM_CITY_JSON_KEY = "city"
    _ID_MAPPER = EuroleagueIdMapper()
    _CITY_NAME_FORMATTER = EuroleagueCityNameFormatter()

    def parse_event(self, event: Event) -> list[TeamSeason]:
        try:
            payload = json.loads(event.event_string)
            teams = payload[self._TEAMS_JSON_KEY]
            self._ensure_no_team_is_missing(payload[self._TOTAL_JSON_KEY], teams)
            season_end_year = int(event.get_event_params()["season"])
            return [self._build_team_season(
                team_id=self._ID_MAPPER.get_generic_team_id(self._parse_team_code(team, position)),
                season_end_year=season_end_year,
                name=team[self._TEAM_NAME_JSON_KEY],
                city=self._CITY_NAME_FORMATTER.capitalize_city_name(team[self._TEAM_CITY_JSON_KEY]))
                for position, team in enumerate(teams)]
        except (ValueError, KeyError, TypeError) as error:
            raise EventParseError(event, repr(error)) from error

    def _ensure_no_team_is_missing(self, total, teams: list) -> None:
        if total != len(teams):
            raise ValueError(f"the payload announces {total} teams but contains {len(teams)}.")

    def _parse_team_code(self, team: dict, position: int) -> str:
        team_code = team[self._TEAM_CODE_JSON_KEY]
        if not isinstance(team_code, str) or not team_code.strip():
            raise ValueError(f"team #{position} has no valid code: {team_code!r}.")
        return team_code.strip()
