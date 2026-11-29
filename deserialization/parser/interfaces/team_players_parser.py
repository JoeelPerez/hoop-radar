from abc import ABC, abstractmethod

from common.config import TEAM_PLAYERS_EVENT_NAME
from common.events.event import Event
from deserialization.parser.interfaces.event_parser import EventParser
from model.id.player_id import PlayerId


class TeamPlayersParser(EventParser, ABC):

    event_type = TEAM_PLAYERS_EVENT_NAME

    @abstractmethod
    def parse_event(self, event: Event) -> list[PlayerId]:
        pass
