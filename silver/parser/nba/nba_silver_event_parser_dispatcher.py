from common.config import NBA_SOURCE_IDENTIFIER
from deserialization.parser.event_parser import EventParser
from deserialization.parser.event_parser_dispatcher import EventParserDispatcher
from silver.parser.nba.nba_match_stats_parser import NbaMatchStatsParser
from silver.parser.nba.nba_matches_parser import NbaMatchesParser
from silver.parser.nba.nba_player_info_parser import NbaPlayerInfoParser
from silver.parser.nba.nba_team_info_parser import NbaTeamInfoParser
from silver.parser.nba.nba_team_season_players_parser import NbaTeamSeasonPlayersParser
from silver.parser.nba.nba_team_seasons_parser import NbaTeamSeasonsParser


class NbaSilverEventParserDispatcher(EventParserDispatcher):

    league = NBA_SOURCE_IDENTIFIER

    def _build_event_parsers(self) -> list[EventParser]:
        return [
            NbaMatchStatsParser(),
            NbaMatchesParser(),
            NbaPlayerInfoParser(),
            NbaTeamInfoParser(),
            NbaTeamSeasonPlayersParser(),
            NbaTeamSeasonsParser()
        ]