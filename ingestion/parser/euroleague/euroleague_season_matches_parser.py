from common.events.event import Event
from common.id_mappers.euroleague_id_mapper import EuroleagueIdMapper
from common.reader.xml_element_reader import XmlElementReader
from deserialization.parser.error.event_parse_error import EventParseError
from ingestion.parser.interfaces.season_matches_parser import SeasonMatchesParser
from model.id.match_id import MatchId


class EuroleagueSeasonMatchesParser(SeasonMatchesParser):

    _GAMES_XML_TAG = "game"
    _GAME_CODE_XML_TAG = "gamecode"
    _PLAYED_XML_TAG = "played"
    _PLAYED_TEXT = "true"
    _NOT_PLAYED_TEXT = "false"
    _ROOT_XML_TAG = "results"
    _ID_MAPPER = EuroleagueIdMapper()

    def parse_event(self, event: Event) -> list[MatchId]:
        games_xml_readers = self._get_root_xml_reader(event).children_on_tag(self._GAMES_XML_TAG)
        season_end_year = self._get_season_end_year(event)
        return [self._parse_game_id(game_xml_reader, season_end_year, event) for game_xml_reader in games_xml_readers
                if self._has_been_played(game_xml_reader, event)]

    def _get_root_xml_reader(self, event: Event) -> XmlElementReader:
        root_xml_reader = XmlElementReader.parse(event.event_string)
        if root_xml_reader.tag != self._ROOT_XML_TAG:
            raise EventParseError(event, f"the root element is {root_xml_reader.tag!r}, expected {self._ROOT_XML_TAG!r}.")
        return root_xml_reader

    def _has_been_played(self, game_xml_reader: XmlElementReader, event: Event) -> bool:
        try:
            played_text = game_xml_reader.text_on_tag(self._PLAYED_XML_TAG)
            if played_text not in (self._PLAYED_TEXT, self._NOT_PLAYED_TEXT):
                raise ValueError(f"unexpected value of {self._PLAYED_XML_TAG}: {played_text!r}.")
            return played_text == self._PLAYED_TEXT
        except ValueError as error:
            game_code = game_xml_reader.optional_text_on_tag(self._GAME_CODE_XML_TAG) or "<unknown>"
            raise EventParseError(event, f"game {game_code}: {error!r}") from error

    def _parse_game_id(self, game_xml_reader: XmlElementReader, season_end_year: int, event: Event) -> MatchId:
        try:
            match_id = self._ID_MAPPER.get_generic_match_id(game_xml_reader.text_on_tag(self._GAME_CODE_XML_TAG))
            self._ensure_match_belongs_to_season(match_id, season_end_year)
            return match_id
        except ValueError as error:
            game_code = game_xml_reader.optional_text_on_tag(self._GAME_CODE_XML_TAG) or "<unknown>"
            raise EventParseError(event, f"game {game_code}: {error!r}") from error

    def _ensure_match_belongs_to_season(self, match_id: MatchId, season_end_year: int) -> None:
        if match_id.season_end_year != season_end_year:
            raise ValueError("the game code does not belong to the season of the event.")

    def _get_season_end_year(self, event: Event) -> int:
        return int(event.get_event_params()["season"])
