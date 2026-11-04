from common.config import MATCH_STATS_EVENT_NAME
from common.file_system_event_layout import FileSystemEventLayout
from ingestion.inventory.event_inventory import EventInventory


class FileSystemEventInventory(EventInventory):

    def __init__(self, layout: FileSystemEventLayout):
        self.layout = layout

    def players_in_inventory(self):
        pass

    def teams_in_inventory(self):
        pass

    def match_stats_in_inventory(self, league, season_start_year) -> set[str]:
        return self.layout.find_files_in_folder(league, MATCH_STATS_EVENT_NAME,
                                                {"season": season_start_year})