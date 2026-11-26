from dataclasses import dataclass


@dataclass(frozen=True)
class MatchId:
    league: str
    season: int
    match_number: int

    def to_string(self):
        return f"{self.league}_{self.season}_{self.match_number}"