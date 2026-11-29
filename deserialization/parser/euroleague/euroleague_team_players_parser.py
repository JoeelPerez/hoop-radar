from common.events.event import Event
from deserialization.parser.interfaces.team_players_parser import TeamPlayersParser
from model.id.player_id import PlayerId


class EuroleagueTeamPlayersParser(TeamPlayersParser):

    def parse_event(self, event: Event) -> list[PlayerId]:
        pass