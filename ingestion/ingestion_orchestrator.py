from deserialization.parser.interfaces.season_matches_parser import SeasonMatchesParser
from ingestion.downloader.event_downloader import EventDownloader
from ingestion.inventory.event_inventory import EventInventory
from ingestion.storage.event_storage import EventStorage
from model.match_id import MatchId


class IngestionOrchestrator:

    def __init__(self, downloader: EventDownloader, storage: EventStorage,
                 season_matches_parser: SeasonMatchesParser, inventory: EventInventory):
        self.downloader = downloader
        self.storage = storage
        self.season_matches_parser = season_matches_parser
        self.inventory = inventory

    def ingest_full_season(self, season_end_year: int):
        season_match_ids = self.ingest_season_matches(season_end_year)
        inventory_match_ids = self.inventory.match_stats_in_inventory(season_end_year)
        pending_ids = [match_id for match_id in season_match_ids if match_id not in inventory_match_ids]
        downloaded_ids, failed_ids = self.ingest_matches(pending_ids)
        return downloaded_ids, failed_ids

    def ingest_season_information(self, season_end_year):
        season_information_event = self.downloader.download_season_information(season_end_year)
        self.storage.store_event(season_information_event)

    def ingest_season_matches(self, season_end_year: int) -> list[MatchId]:
        season_matches_event = self.downloader.download_matches_in_season(season_end_year)
        self.storage.store_event(season_matches_event)
        return self.season_matches_parser.parse_event(season_matches_event)

    def ingest_matches(self, match_ids: list[MatchId]):
        downloaded_ids, failed_ids = [], []
        for match_id in match_ids:
            try:
                self.ingest_match(match_id)
                downloaded_ids.append(match_id)
            except Exception as error:
                print(f"Error while ingesting match: {match_id.to_string()}\nError: {error}")
                failed_ids.append(match_id)
        print(f"Downloaded matches: {len(downloaded_ids)}\nFailed matches: {len(failed_ids)}")
        return downloaded_ids, failed_ids

    def ingest_match(self, match_id: MatchId) -> None:
        match_stat_event = self.downloader.download_stats_of_match(match_id)
        self.storage.store_event(match_stat_event)
