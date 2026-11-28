from common.config import EUROLEAGUE_SOURCE_IDENTIFIER
from common.id_mappers.id_mapper import IdMapper
from model.match_id import MatchId


class EuroleagueIdMapper(IdMapper):

    COMPETITION_CODE = "E"
    _SEPARATOR = "_"

    def get_generic_id(self, league_id):
        season_part, match_number = league_id.split(self._SEPARATOR)
        season_start_year = int(season_part.removeprefix(self.COMPETITION_CODE))
        return MatchId(EUROLEAGUE_SOURCE_IDENTIFIER, season_start_year + 1, int(match_number))

    def get_league_id(self, generic_id):
        season_start_year = generic_id.season_end_year - 1
        return f"{self.COMPETITION_CODE}{season_start_year}{self._SEPARATOR}{generic_id.match_number}"