from common.config import EUROLEAGUE_SOURCE_IDENTIFIER
from deserialization.parser.euroleague.euroleague_match_stats_parser import EuroleagueMatchStatsParser
from deserialization.parser.euroleague.euroleague_player_info_parser import EuroleaguePlayerInfoParser
from deserialization.parser.euroleague.euroleague_season_matches_paser import EuroleagueSeasonMatchesParser
from deserialization.parser.euroleague.euroleague_season_teams_parser import EuroleagueSeasonTeamsParser
from deserialization.parser.euroleague.euroleague_team_info_parser import EuroleagueTeamInfoParser
from deserialization.parser.euroleague.euroleague_team_players_parser import EuroleagueTeamPlayersParser
from deserialization.parser.interfaces.event_parser import EventParser
from deserialization.parser.interfaces.event_parser_dispatcher import EventParserDispatcher


class EuroleagueEventParserDispatcher(EventParserDispatcher):

    league = EUROLEAGUE_SOURCE_IDENTIFIER

    def _build_event_parsers(self) -> list[EventParser]:
        return [
            EuroleagueSeasonMatchesParser(),
            EuroleagueSeasonTeamsParser(),
            EuroleagueTeamPlayersParser(),
            EuroleagueTeamInfoParser(),
            EuroleaguePlayerInfoParser(),
            EuroleagueMatchStatsParser()
        ]
