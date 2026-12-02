from dataclasses import dataclass

from model.id.match_id import MatchId
from model.stats.player_match_stats import PlayerMatchStats
from model.stats.team_match_stats import TeamMatchStats


@dataclass(frozen=True)
class MatchStats:
    match_id: MatchId
    team_stats: tuple[TeamMatchStats, ...]
    player_stats: tuple[PlayerMatchStats, ...]
