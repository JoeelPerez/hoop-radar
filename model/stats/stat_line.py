from dataclasses import dataclass


@dataclass(frozen=True)
class StatLine:
    points: int | None = None
    field_goals_made: int | None = None
    field_goals_attempted: int | None = None
    field_goals_percentage: float | None = None
    two_points_made: int | None = None
    two_points_attempted: int | None = None
    two_points_percentage: float | None = None
    three_points_made: int | None = None
    three_points_attempted: int | None = None
    three_points_percentage: float | None = None
    free_throws_made: int | None = None
    free_throws_attempted: int | None = None
    free_throws_percentage: float | None = None
    offensive_rebounds: int | None = None
    defensive_rebounds: int | None = None
    rebounds: int | None = None
    assists: int | None = None
    steals: int | None = None
    blocks: int | None = None
    turnovers: int | None = None
    personal_fouls: int | None = None
    valuation: int | None = None
    blocks_against: int | None = None
    fouls_received: int | None = None
