from common.config import MATCH_STATS_EVENT_NAME
from common.file_system_event_layout import FileSystemEventLayout
from ingestion.inventory.event_inventory import EventInventory
from model.match_id import MatchId


class FileSystemEventInventory(EventInventory):

    def __init__(self, layout: FileSystemEventLayout, league):
        super().__init__(league)
        self.layout = layout

    def players_in_inventory(self):
        pass

    def teams_in_inventory(self):
        pass

    def match_stats_in_inventory(self, season_end_year) -> set[MatchId]:

        matches_number =  self.layout.find_files_in_folder(self.league, MATCH_STATS_EVENT_NAME,
                                                {"season": season_end_year})
        return {MatchId(self.league, season_end_year, int(match)) for match in matches_number}
