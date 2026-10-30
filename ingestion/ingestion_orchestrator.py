from deserialization.parser.interfaces.season_matches_parser import SeasonMatchesParser
from ingestion.downloader.event_downloader import EventDownloader
from ingestion.storage.event_storage import EventStorage


class IngestionOrchestrator:

    def __init__(self, downloader: EventDownloader, storage: EventStorage, season_matches_parser: SeasonMatchesParser):
        self.downloader = downloader
        self.storage = storage
        self.season_matches_parser = season_matches_parser

    def ingest_full_season(self, season_start_year: int):
       season_matches_event =  self.downloader.download_season_matches(season_start_year)
       self.storage.store_event(season_matches_event)
       for match in self.season_matches_parser.parse_event(season_matches_event):
           self.ingest_match(match.id)

    def ingest_match(self, match_id):
        match_stat_event = self.downloader.download_stats_of_match(match_id)
        self.storage.store_event(match_stat_event)
