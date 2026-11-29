from common.config import NBA_SOURCE_IDENTIFIER
from common.id_mappers.id_mapper import IdMapper
from model.id.match_id import MatchId
from model.id.player_id import PlayerId
from model.id.team_id import TeamId


class NbaIdMapper(IdMapper):

    _MATCH_ID_LENGTH = 10
    _SEASON_START_YEAR_DIGITS = slice(3, 5)
    _CENTURY = 2000

    def get_generic_match_id(self, league_match_id) -> MatchId:
        if not self._is_valid_match_id(league_match_id):
            raise ValueError(f"Invalid NBA match id: {league_match_id!r}")
        season_start_year = self._CENTURY + int(league_match_id[self._SEASON_START_YEAR_DIGITS])
        return MatchId(NBA_SOURCE_IDENTIFIER, season_start_year + 1, league_match_id)

    def _is_valid_match_id(self, league_match_id) -> bool:
        return (isinstance(league_match_id, str) and len(league_match_id) == self._MATCH_ID_LENGTH
                and league_match_id.isascii() and league_match_id.isdigit())

    def get_league_match_id(self, generic_match_id: MatchId):
        return generic_match_id.match_number

    def get_generic_team_id(self, league_team_id) -> TeamId:
        return TeamId(NBA_SOURCE_IDENTIFIER, str(league_team_id))

    def get_league_team_id(self, generic_team_id: TeamId):
        return generic_team_id.team_code

    def get_generic_player_id(self, league_player_id) -> PlayerId:
        return PlayerId(NBA_SOURCE_IDENTIFIER, str(league_player_id))

    def get_league_player_id(self, generic_player_id: PlayerId):
        return generic_player_id.player_code
