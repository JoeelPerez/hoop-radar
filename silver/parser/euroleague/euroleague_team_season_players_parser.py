import json
from datetime import date

from common.events.event import Event
from common.id_mappers.euroleague_id_mapper import EuroleagueIdMapper
from deserialization.parser.error.event_parse_error import EventParseError
from model.membership_basis import MembershipBasis
from model.team_season_player import TeamSeasonPlayer
from silver.parser.interfaces.team_season_players_parser import TeamSeasonPlayersParser


class EuroleagueTeamSeasonPlayersParser(TeamSeasonPlayersParser):

    _PLAYER_ENTRY_TYPE = "J"
    _ENTRY_TYPE_JSON_KEY = "type"
    _PERSON_JSON_KEY = "person"
    _PLAYER_CODE_JSON_KEY = "code"
    _CLUB_JSON_KEY = "club"
    _CLUB_CODE_JSON_KEY = "code"
    _SEASON_JSON_KEY = "season"
    _SEASON_START_YEAR_JSON_KEY = "year"
    _START_DATE_JSON_KEY = "startDate"
    _END_DATE_JSON_KEY = "endDate"
    _ACTIVE_JSON_KEY = "active"
    _DATE_TIME_SEPARATOR = "T"
    _ID_MAPPER = EuroleagueIdMapper()

    def parse_event(self, event: Event) -> list[TeamSeasonPlayer]:
        try:
            entries = self._parse_entries(event)
            team_code = event.get_event_params()["team_id"]
            season_end_year = int(event.get_event_params()["season"])
            memberships = []
            for position, entry in enumerate(entries):
                if entry[self._ENTRY_TYPE_JSON_KEY] == self._PLAYER_ENTRY_TYPE:
                    self._ensure_entry_belongs_to_team_season(entry, team_code, season_end_year, position)
                    memberships.append(self._build_team_season_player(
                        team_id=self._ID_MAPPER.get_generic_team_id(team_code),
                        player_id=self._ID_MAPPER.get_generic_player_id(entry[self._PERSON_JSON_KEY][self._PLAYER_CODE_JSON_KEY]),
                        season_end_year=season_end_year,
                        membership_basis=MembershipBasis.ROSTER,
                        start_date=self._get_date(entry[self._START_DATE_JSON_KEY]),
                        end_date=self._get_date(entry[self._END_DATE_JSON_KEY]),
                        is_active=entry[self._ACTIVE_JSON_KEY]))
            return memberships
        except (ValueError, KeyError, TypeError, IndexError) as error:
            raise EventParseError(event, repr(error)) from error

    def _parse_entries(self, event: Event) -> list:
        entries = json.loads(event.event_string)
        if not isinstance(entries, list):
            raise ValueError(f"expected a list of entries, got {type(entries).__name__}.")
        return entries

    def _ensure_entry_belongs_to_team_season(self, entry: dict, team_code: str, season_end_year: int,
                                             position: int) -> None:
        club_code = entry[self._CLUB_JSON_KEY][self._CLUB_CODE_JSON_KEY]
        if club_code != team_code:
            raise ValueError(f"entry #{position} belongs to the club {club_code!r}, not to {team_code!r}.")
        entry_season_end_year = entry[self._SEASON_JSON_KEY][self._SEASON_START_YEAR_JSON_KEY] + 1
        if entry_season_end_year != season_end_year:
            raise ValueError(f"entry #{position} belongs to the season {entry_season_end_year}, not to {season_end_year}.")

    def _get_date(self, date_time_text: str) -> date:
        return date.fromisoformat(date_time_text.split(self._DATE_TIME_SEPARATOR)[0])
