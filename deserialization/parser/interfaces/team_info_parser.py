from abc import abstractmethod, ABC
from datetime import date, datetime, timezone

from common.config import TEAM_INFORMATION_EVENT_NAME
from common.events.event import Event
from deserialization.parser.interfaces.event_parser import EventParser
from model.id.team_id import TeamId
from model.team import Team


class TeamInfoParser(EventParser, ABC):

    event_type = TEAM_INFORMATION_EVENT_NAME

    @abstractmethod
    def parse_event(self, event: Event) -> Team:
        pass

    def _build_team(self, team_id: TeamId, name: str, short_name: str, abbreviation: str, city: str, country: str,
                    snapshot_date: date, founded_year: int | None = None, arena_name: str | None = None,
                    arena_capacity: int | None = None, arena_address: str | None = None,
                    website: str | None = None, owner: str | None = None, general_manager: str | None = None,
                    head_coach: str | None = None, development_league_affiliation: str | None = None,
                    president: str | None = None) -> Team:
        return Team(
            team_id=team_id,
            name=name,
            short_name=short_name,
            abbreviation=abbreviation,
            city=city,
            country=country,
            snapshot_date=snapshot_date,
            founded_year=founded_year,
            arena_name=arena_name,
            arena_capacity=arena_capacity,
            arena_address=arena_address,
            website=website,
            owner=owner,
            general_manager=general_manager,
            head_coach=head_coach,
            development_league_affiliation=development_league_affiliation,
            president=president)

    def _get_snapshot_date(self, event: Event) -> date:
        return datetime.fromtimestamp(event.get_event_date(), timezone.utc).date()

    def _ensure_information_belongs_to_team(self, team_id, team_code: str) -> None:
        if str(team_id) != team_code:
            raise ValueError(f"the information belongs to the team {team_id!r}, not to {team_code!r}.")

    def _text_or_none(self, text) -> str | None:
        return text or None
