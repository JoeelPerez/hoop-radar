from common.config import EUROLEAGUE_SOURCE_IDENTIFIER
from ingestion.parser.euroleague.euroleague_season_matches_parser import EuroleagueSeasonMatchesParser
from ingestion.parser.euroleague.euroleague_season_teams_parser import EuroleagueSeasonTeamsParser
from ingestion.parser.euroleague.euroleague_team_players_parser import EuroleagueTeamPlayersParser
from deserialization.parser.event_parser import EventParser
from deserialization.parser.event_parser_dispatcher import EventParserDispatcher


class EuroleagueIngestionEventParserDispatcher(EventParserDispatcher):

    league = EUROLEAGUE_SOURCE_IDENTIFIER

    def _build_event_parsers(self) -> list[EventParser]:
        return [
            EuroleagueSeasonMatchesParser(),
            EuroleagueSeasonTeamsParser(),
            EuroleagueTeamPlayersParser()
        ]
