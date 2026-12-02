from abc import abstractmethod, ABC
from datetime import date, datetime, timezone

from common.config import PLAYERS_INFORMATION_EVENT_NAME
from common.events.event import Event
from deserialization.parser.interfaces.event_parser import EventParser
from model.id.player_id import PlayerId
from model.id.team_id import TeamId
from model.player import Player
from model.position import Position


class PlayerInfoParser(EventParser, ABC):

    event_type = PLAYERS_INFORMATION_EVENT_NAME

    @abstractmethod
    def parse_event(self, event: Event) -> Player:
        pass

    def _build_player(self, player_id: PlayerId, first_name: str, last_name: str, display_name: str,
                      birth_date: date, birth_country: str, snapshot_date: date, nationality: str | None = None,
                      legal_first_name: str | None = None, legal_last_name: str | None = None,
                      height_centimeters: float | None = None, weight_kilograms: float | None = None,
                      position: Position | None = None, secondary_position: Position | None = None,
                      current_team_id: TeamId | None = None, is_active: bool | None = None,
                      school: str | None = None, draft_year: int | None = None, draft_round: int | None = None,
                      draft_pick: int | None = None, first_season: int | None = None,
                      last_season: int | None = None) -> Player:
        return Player(
            player_id=player_id,
            first_name=first_name,
            last_name=last_name,
            display_name=display_name,
            birth_date=birth_date,
            birth_country=birth_country,
            snapshot_date=snapshot_date,
            nationality=nationality,
            legal_first_name=legal_first_name,
            legal_last_name=legal_last_name,
            height_centimeters=height_centimeters,
            weight_kilograms=weight_kilograms,
            position=position,
            secondary_position=secondary_position,
            current_team_id=current_team_id,
            is_active=is_active,
            school=school,
            draft_year=draft_year,
            draft_round=draft_round,
            draft_pick=draft_pick,
            first_season=first_season,
            last_season=last_season)

    def _get_snapshot_date(self, event: Event) -> date:
        return datetime.fromtimestamp(event.get_event_date(), timezone.utc).date()

    def _ensure_information_belongs_to_player(self, player_id, player_code: str) -> None:
        if str(player_id) != player_code:
            raise ValueError(f"the information belongs to the player {player_id!r}, not to {player_code!r}.")

    def _text_or_none(self, text) -> str | None:
        return text or None
