import json

from common.events.event import Event
from deserialization.parser.error.event_parse_error import EventParseError
from deserialization.parser.interfaces.season_teams_parser import SeasonTeamsParser
from model.id.team_id import TeamId


class EuroleagueSeasonTeamsParser(SeasonTeamsParser):

    _TEAMS_JSON_KEY = "data"
    _TOTAL_JSON_KEY = "total"
    _TEAM_CODE_JSON_KEY = "code"

    def parse_event(self, event: Event) -> list[TeamId]:
        try:
            payload = json.loads(event.event_string)
            teams = payload[self._TEAMS_JSON_KEY]
            self._ensure_no_team_is_missing(payload[self._TOTAL_JSON_KEY], teams)
            return [TeamId(event.get_league_event(), self._parse_team_code(team, position))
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
