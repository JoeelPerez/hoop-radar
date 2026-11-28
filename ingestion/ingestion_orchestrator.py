from common.id_mappers.id_mapper import IdMapper
from deserialization.parser.interfaces.season_matches_parser import SeasonMatchesParser
from ingestion.downloader.event_downloader import EventDownloader
from ingestion.inventory.event_inventory import EventInventory
from ingestion.storage.event_storage import EventStorage


class IngestionOrchestrator:

    def __init__(self, downloader: EventDownloader, storage: EventStorage, season_matches_parser: SeasonMatchesParser, id_mapper: IdMapper, inventory: EventInventory):
        self.downloader = downloader
        self.storage = storage
        self.season_matches_parser = season_matches_parser
        self.id_mapper = id_mapper
        self.inventory = inventory

    def ingest_full_season(self, season_end_year: int):
       season_matches_event =  self.downloader.download_season_matches(season_end_year)
       self.storage.store_event(season_matches_event)
       inventories_match_ids = self.inventory.match_stats_in_inventory(season_end_year)
       for match in self.season_matches_parser.parse_event(season_matches_event):
           if match.id not in inventories_match_ids:
               self.ingest_match(match.id)

    def ingest_match(self, match_id):
        match_stat_event = self.downloader.download_stats_of_match(match_id)
        self.storage.store_event(match_stat_event)
