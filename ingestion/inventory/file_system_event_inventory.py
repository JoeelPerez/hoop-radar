from common.config import MATCH_STATS_EVENT_NAME, TEAM_INFORMATION_EVENT_NAME, PLAYERS_INFORMATION_EVENT_NAME
from common.file_system_event_layout import FileSystemEventLayout
from ingestion.inventory.event_inventory import EventInventory
from model.id.match_id import MatchId
from model.id.player_id import PlayerId
from model.id.team_id import TeamId


class FileSystemEventInventory(EventInventory):

    def __init__(self, layout: FileSystemEventLayout, league):
        super().__init__(league)
        self.layout = layout

    def players_in_inventory(self) :
        players_code = self.layout.find_files_in_folder(self.league, PLAYERS_INFORMATION_EVENT_NAME, {})
        return {PlayerId(self.league, player_code) for player_code in players_code}

    def teams_in_inventory(self):
        team_codes = self.layout.find_files_in_folder(self.league, TEAM_INFORMATION_EVENT_NAME,{})
        return {TeamId(self.league, team_code) for team_code in team_codes}

    def match_stats_in_inventory(self, season_end_year):
        matches_number =  self.layout.find_files_in_folder(self.league, MATCH_STATS_EVENT_NAME,
                                                {"season": season_end_year})
        return {MatchId(self.league, season_end_year, int(match)) for match in matches_number}
