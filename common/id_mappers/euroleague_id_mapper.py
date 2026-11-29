from common.config import EUROLEAGUE_SOURCE_IDENTIFIER
from common.id_mappers.id_mapper import IdMapper
from model.id.match_id import MatchId
from model.id.player_id import PlayerId
from model.id.team_id import TeamId


class EuroleagueIdMapper(IdMapper):

    COMPETITION_CODE = "E"
    _SEPARATOR = "_"

    def get_generic_match_id(self, league_match_id):
        season_part, match_number = league_match_id.split(self._SEPARATOR)
        season_start_year = int(season_part.removeprefix(self.COMPETITION_CODE))
        return MatchId(EUROLEAGUE_SOURCE_IDENTIFIER, season_start_year + 1, match_number)

    def get_league_match_id(self, generic_match_id):
        season_start_year = generic_match_id.season_end_year - 1
        return f"{self.COMPETITION_CODE}{season_start_year}{self._SEPARATOR}{generic_match_id.match_number}"

    def get_generic_team_id(self, league_team_id) -> TeamId:
        return TeamId(EUROLEAGUE_SOURCE_IDENTIFIER, league_team_id)

    def get_league_team_id(self, generic_team_id):
        return generic_team_id.team_code

    def get_generic_player_id(self, league_player_id) -> PlayerId:
        return PlayerId(EUROLEAGUE_SOURCE_IDENTIFIER, league_player_id)

    def get_league_player_id(self, generic_player_id: PlayerId):
        return generic_player_id.player_code
