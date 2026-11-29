from dataclasses import dataclass


@dataclass(frozen=True)
class TeamId:
    league: str
    team_code: str

    def to_string(self):
        return f"{self.league}_{self.team_code}"