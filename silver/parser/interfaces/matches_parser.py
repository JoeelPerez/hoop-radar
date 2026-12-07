from abc import ABC, abstractmethod
from datetime import date, datetime, time

from common.config import SEASON_MATCHES_EVENT_NAME
from common.events.event import Event
from deserialization.parser.event_parser import EventParser
from model.id.match_id import MatchId
from model.id.team_id import TeamId
from model.match import Match
from model.phase import Phase


class MatchesParser(EventParser, ABC):

    event_type = SEASON_MATCHES_EVENT_NAME

    @abstractmethod
    def parse_event(self, event: Event) -> list[Match]:
        pass

    def _build_match(self, match_id: MatchId, phase: Phase, match_date: date, home_team_id: TeamId,
                     away_team_id: TeamId, home_score: int, away_score: int, overtimes: int | None = None,
                     round_label: str | None = None, matchday: int | None = None,
                     local_tipoff_time: time | None = None, utc_tipoff_instant: datetime | None = None,
                     is_neutral_venue: bool | None = None, arena_name: str | None = None,
                     arena_city: str | None = None) -> Match:
        return Match(
            match_id=match_id,
            phase=phase,
            match_date=match_date,
            home_team_id=home_team_id,
            away_team_id=away_team_id,
            home_score=home_score,
            away_score=away_score,
            overtimes=overtimes,
            round_label=round_label,
            matchday=matchday,
            local_tipoff_time=local_tipoff_time,
            utc_tipoff_instant=utc_tipoff_instant,
            is_neutral_venue=is_neutral_venue,
            arena_name=arena_name,
            arena_city=arena_city)

    def _text_or_none(self, text) -> str | None:
        return text or None
