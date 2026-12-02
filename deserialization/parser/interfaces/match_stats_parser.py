from abc import ABC, abstractmethod

from common.config import MATCH_STATS_EVENT_NAME
from common.events.event import Event
from deserialization.parser.interfaces.event_parser import EventParser
from model.id.match_id import MatchId
from model.id.player_id import PlayerId
from model.id.team_id import TeamId
from model.position import Position
from model.stats.match_stats import MatchStats
from model.stats.player_match_stats import PlayerMatchStats
from model.stats.stat_line import StatLine
from model.stats.team_match_stats import TeamMatchStats


class MatchStatsParser(EventParser, ABC):

    event_type = MATCH_STATS_EVENT_NAME
    _PERCENTAGE_DECIMALS = 3

    @abstractmethod
    def parse_event(self, event: Event) -> MatchStats:
        pass

    def _build_match_stats(self, match_id: MatchId, team_stats: tuple[TeamMatchStats, ...],
                           player_stats: tuple[PlayerMatchStats, ...]) -> MatchStats:
        return MatchStats(match_id=match_id, team_stats=team_stats, player_stats=player_stats)

    def _build_team_match_stats(self, match_id: MatchId, team_id: TeamId, is_home: bool, stat_line: StatLine,
                                seconds_played: int | None = None, coach_code: str | None = None,
                                coach_name: str | None = None, unassigned_offensive_rebounds: int | None = None,
                                unassigned_defensive_rebounds: int | None = None,
                                unassigned_rebounds: int | None = None,
                                unassigned_turnovers: int | None = None) -> TeamMatchStats:
        return TeamMatchStats(
            match_id=match_id,
            team_id=team_id,
            is_home=is_home,
            stat_line=stat_line,
            seconds_played=seconds_played,
            coach_code=coach_code,
            coach_name=coach_name,
            unassigned_offensive_rebounds=unassigned_offensive_rebounds,
            unassigned_defensive_rebounds=unassigned_defensive_rebounds,
            unassigned_rebounds=unassigned_rebounds,
            unassigned_turnovers=unassigned_turnovers)

    def _build_player_match_stats(self, match_id: MatchId, player_id: PlayerId, team_id: TeamId, played: bool,
                                  started: bool, stat_line: StatLine, seconds_played: int | None = None,
                                  reason: str | None = None, position: Position | None = None,
                                  jersey_number: str | None = None,
                                  plus_minus: int | None = None) -> PlayerMatchStats:
        return PlayerMatchStats(
            match_id=match_id,
            player_id=player_id,
            team_id=team_id,
            played=played,
            started=started,
            stat_line=stat_line,
            seconds_played=seconds_played,
            reason=reason,
            position=position,
            jersey_number=jersey_number,
            plus_minus=plus_minus)

    def _ensure_statistics_belong_to_match(self, match_code: str, event_match_code: str) -> None:
        if match_code != event_match_code:
            raise ValueError(f"the information belongs to the match {match_code!r}, not to {event_match_code!r}.")

    def _calculate_percentage_or_none(self, made: int, attempted: int) -> float | None:
        return round(made / attempted, self._PERCENTAGE_DECIMALS) if attempted > 0 else None

    def _to_whole_number(self, number: float) -> int:
        whole_number = int(number)
        if whole_number != number:
            raise ValueError(f"{number!r} is not a whole number.")
        return whole_number

    def _text_or_none(self, text) -> str | None:
        return text or None
