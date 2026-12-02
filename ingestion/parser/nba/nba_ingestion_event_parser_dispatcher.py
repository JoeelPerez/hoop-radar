from common.config import NBA_SOURCE_IDENTIFIER
from deserialization.parser.event_parser import EventParser
from deserialization.parser.event_parser_dispatcher import EventParserDispatcher
from ingestion.parser.nba.nba_season_matches_parser import NbaSeasonMatchesParser
from ingestion.parser.nba.nba_season_teams_parser import NbaSeasonTeamsParser
from ingestion.parser.nba.nba_team_players_parser import NbaTeamPlayersParser


class NbaIngestionEventParserDispatcher(EventParserDispatcher):

    league = NBA_SOURCE_IDENTIFIER

    def _build_event_parsers(self) -> list[EventParser]:
        return [
            NbaTeamPlayersParser(),
            NbaSeasonMatchesParser(),
            NbaSeasonTeamsParser()
        ]