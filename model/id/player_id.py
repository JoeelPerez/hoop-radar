from dataclasses import dataclass


@dataclass(frozen=True)
class PlayerId:
    league: str
    player_code: str

    def to_string(self):
        return f"{self.league}_{self.player_code}"