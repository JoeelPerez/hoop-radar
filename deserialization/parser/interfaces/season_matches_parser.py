from abc import ABC, abstractmethod

from common.config import SEASON_MATCHES_EVENT_NAME
from common.events.event import Event
from deserialization.parser.interfaces.event_parser import EventParser
from model.match import Match


class SeasonMatchesParser(EventParser, ABC):

    event_type = SEASON_MATCHES_EVENT_NAME

    @abstractmethod
    def parse_event(self, event: Event) -> list[Match]:
        pass

    def _build_match(self, source_league, game_id, season_end_year, home_team_id, away_team_id, played,
                     competition_phase, scheduled_at, home_score, away_score) -> Match:
        return Match(
            source_league=source_league,
            id=game_id,
            season_end_year=season_end_year,
            home_team_id=home_team_id,
            away_team_id=away_team_id,
            played=played,
            competition_phase=competition_phase,
            scheduled_at=scheduled_at,
            home_score=home_score,
            away_score=away_score)
