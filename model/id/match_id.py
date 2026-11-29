from dataclasses import dataclass


@dataclass(frozen=True)
class MatchId:
    league: str
    season_end_year: int
    match_number: str

    def to_string(self):
        return f"{self.league}_{self.season_end_year}_{self.match_number}"