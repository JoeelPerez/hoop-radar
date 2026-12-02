from common.config import NBA_SOURCE_IDENTIFIER
from deserialization.parser.interfaces.event_parser import EventParser
from deserialization.parser.interfaces.event_parser_dispatcher import EventParserDispatcher
from deserialization.parser.nba.nba_match_stats_parser import NbaMatchStatsParser
from deserialization.parser.nba.nba_player_info_parser import NbaPlayerInfoParser
from deserialization.parser.nba.nba_season_matches_parser import NbaSeasonMatchesParser
from deserialization.parser.nba.nba_season_teams_parser import NbaSeasonTeamsParser
from deserialization.parser.nba.nba_team_info_parser import NbaTeamInfoParser
from deserialization.parser.nba.nba_team_players_parser import NbaTeamPlayersParser


class NbaEventParserDispatcher(EventParserDispatcher):

    league = NBA_SOURCE_IDENTIFIER

    def _build_event_parsers(self) -> list[EventParser]:
        return [
            NbaTeamPlayersParser(),
            NbaSeasonMatchesParser(),
            NbaSeasonTeamsParser(),
            NbaTeamInfoParser(),
            NbaPlayerInfoParser(),
            NbaMatchStatsParser()
        ]