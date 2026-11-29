from deserialization.parser.interfaces.event_parser_dispatcher import EventParserDispatcher
from ingestion.downloader.event_downloader import EventDownloader
from ingestion.inventory.event_inventory import EventInventory
from ingestion.storage.event_storage import EventStorage
from model.id.match_id import MatchId
from model.id.player_id import PlayerId
from model.id.team_id import TeamId


class IngestionOrchestrator:

    def __init__(self, downloader: EventDownloader, storage: EventStorage,
                 event_parser_dispatcher: EventParserDispatcher, inventory: EventInventory):
        self.downloader = downloader
        self.storage = storage
        self.event_parser_dispatcher = event_parser_dispatcher
        self.inventory = inventory

    def ingest_full_season(self, season_end_year: int):
        season_match_ids = self.ingest_matches_in_season(season_end_year)
        inventory_match_ids = self.inventory.match_stats_in_inventory(season_end_year)
        self.ingest_matches([match_id for match_id in season_match_ids if match_id not in inventory_match_ids])
        season_teams_ids = self.ingest_teams_in_season(season_end_year)
        inventory_team_ids = self.inventory.teams_in_inventory()
        self.ingest_teams([team_id for team_id in season_teams_ids if team_id not in inventory_team_ids])
        self._ingest_each(season_teams_ids, lambda team_id: self._ingest_new_players_of_team(team_id, season_end_year),
                          "team rosters")

    def _ingest_new_players_of_team(self, team_id: TeamId, season_end_year: int):
        team_players_id = self.ingest_players_in_team(team_id, season_end_year)
        inventory_players_id = self.inventory.players_in_inventory()
        self.ingest_players([player_id for player_id in team_players_id if player_id not in inventory_players_id],
                            f"players of {team_id.to_string()}")

    def ingest_players_in_team(self, team_id, season_end_year: int):
        team_players_event = self.downloader.download_players_in_team(team_id, season_end_year)
        self.storage.store_event(team_players_event)
        return self.event_parser_dispatcher.parse_event(team_players_event)

    def ingest_teams_in_season(self, season_end_year: int):
        season_teams_event = self.downloader.download_teams_in_season(season_end_year)
        self.storage.store_event(season_teams_event)
        return self.event_parser_dispatcher.parse_event(season_teams_event)

    def ingest_matches_in_season(self, season_end_year: int) -> list[MatchId]:
        season_matches_event = self.downloader.download_matches_in_season(season_end_year)
        self.storage.store_event(season_matches_event)
        return self.event_parser_dispatcher.parse_event(season_matches_event)

    def ingest_matches(self, match_ids: list[MatchId]):
        return self._ingest_each(match_ids, self.ingest_match, "matches")

    def ingest_match(self, match_id: MatchId) -> None:
        match_stat_event = self.downloader.download_stats_of_match(match_id)
        self.storage.store_event(match_stat_event)

    def ingest_teams(self, team_ids: list[TeamId]):
        return self._ingest_each(team_ids, self.ingest_team, "teams")

    def ingest_team(self, team_id: TeamId):
        team_information_event = self.downloader.download_team_information(team_id)
        self.storage.store_event(team_information_event)

    def ingest_players(self, player_ids: list[PlayerId], label: str = "players"):
        return self._ingest_each(player_ids, self.ingest_player, label)

    def ingest_player(self, player_id: PlayerId):
        player_information_event = self.downloader.download_player_information(player_id)
        self.storage.store_event(player_information_event)

    def _ingest_each(self, ids, function, label: str):
        downloaded_ids, failed_ids = [], []
        for id in ids:
            try:
                function(id)
                downloaded_ids.append(id)
            except Exception as error:
                print(f"Error while ingesting {id.to_string()} ({label}): {error}")
                failed_ids.append(id)
        if ids:
            print(f"{label}: {len(downloaded_ids)} downloaded, {len(failed_ids)} failed")
        return downloaded_ids, failed_ids


