from common.config import EUROLEAGUE_SOURCE_IDENTIFIER
from deserialization.parser.event_parser import EventParser
from deserialization.parser.event_parser_dispatcher import EventParserDispatcher
from silver.parser.euroleague.euroleague_match_stats_parser import EuroleagueMatchStatsParser
from silver.parser.euroleague.euroleague_matches_parser import EuroleagueMatchesParser
from silver.parser.euroleague.euroleague_player_info_parser import EuroleaguePlayerInfoParser
from silver.parser.euroleague.euroleague_team_info_parser import EuroleagueTeamInfoParser
from silver.parser.euroleague.euroleague_team_season_players_parser import EuroleagueTeamSeasonPlayersParser
from silver.parser.euroleague.euroleague_team_seasons_parser import EuroleagueTeamSeasonsParser


class EuroleagueSilverEventParserDispatcher(EventParserDispatcher):

    league = EUROLEAGUE_SOURCE_IDENTIFIER

    def _build_event_parsers(self) -> list[EventParser]:
        return [
            EuroleagueMatchStatsParser(),
            EuroleagueMatchesParser(),
            EuroleaguePlayerInfoParser(),
            EuroleagueTeamInfoParser(),
            EuroleagueTeamSeasonPlayersParser(),
            EuroleagueTeamSeasonsParser()
        ]