from datetime import datetime

from common.events.event import Event
from common.id_mappers.euroleague_id_mapper import EuroleagueIdMapper
from common.reader.xml_element_reader import XmlElementReader
from deserialization.parser.error.event_parse_error import EventParseError
from deserialization.parser.interfaces.season_matches_parser import SeasonMatchesParser
from model.match import Match


class EuroleagueSeasonMatchesParser(SeasonMatchesParser):

    _GAMES_XML_TAG = "game"
    _GAME_CODE_XML_TAG = "gamecode"
    _HOME_TEAM_CODE_XML_TAG = "homecode"
    _AWAY_TEAM_CODE_XML_TAG = "awaycode"
    _PLAYED_XML_TAG = "played"
    _COMPETITION_PHASE_XML_TAG = "round"
    _SCHEDULED_DATE_XML_TAG = "date"
    _SCHEDULED_TIME_XML_TAG = "time"
    _HOME_SCORE_XML_TAG = "homescore"
    _AWAY_SCORE_XML_TAG = "awayscore"

    _ROOT_XML_TAG = "results"
    _COMPETITION_CODE = "E"

    _MONTHS = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
               "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}

    _ID_MAPPER = EuroleagueIdMapper()

    def parse_event(self, event: Event) -> list[Match]:
        games_xml_readers =  self._get_root_xml_reader(event).children_on_tag(self._GAMES_XML_TAG)
        return [self._parse_game(game_xml_reader, event) for game_xml_reader in games_xml_readers]

    def _get_root_xml_reader(self, event: Event) -> XmlElementReader:
        root_xml_reader = XmlElementReader.parse(event.event_string)
        if root_xml_reader.tag != self._ROOT_XML_TAG:
            raise EventParseError(event, f"the root element is {root_xml_reader.tag!r}, expected {self._ROOT_XML_TAG!r}.")
        return root_xml_reader

    def _parse_game(self, game_xml_reader: XmlElementReader, event: Event) -> Match:
        try:
            game_code = game_xml_reader.text_on_tag(self._GAME_CODE_XML_TAG)
            self._ensure_game_belongs_to_season(game_code, event)
            return self._build_match(
                source_league=event.get_league_event(),
                game_id=self._ID_MAPPER.get_generic_id(game_code),
                season_end_year=self._get_season_end_year(event),
                home_team_id=game_xml_reader.text_on_tag(self._HOME_TEAM_CODE_XML_TAG),
                away_team_id=game_xml_reader.text_on_tag(self._AWAY_TEAM_CODE_XML_TAG),
                played=self._parse_played(game_xml_reader.text_on_tag(self._PLAYED_XML_TAG)),
                competition_phase=game_xml_reader.optional_text_on_tag(self._COMPETITION_PHASE_XML_TAG),
                scheduled_at=self._parse_scheduled_at(game_xml_reader.optional_text_on_tag(self._SCHEDULED_DATE_XML_TAG),
                                                      game_xml_reader.optional_text_on_tag(self._SCHEDULED_TIME_XML_TAG)),
                home_score=self._parse_score(game_xml_reader.optional_text_on_tag(self._HOME_SCORE_XML_TAG)),
                away_score=self._parse_score(game_xml_reader.optional_text_on_tag(self._AWAY_SCORE_XML_TAG))
            )
        except (ValueError, KeyError) as error:
            game_code = game_xml_reader.optional_text_on_tag(self._GAME_CODE_XML_TAG) or "<unknown>"
            raise EventParseError(event, f"game {game_code}: {error!r}") from error

    def _ensure_game_belongs_to_season(self, game_code: str, event: Event) -> None:
        if not game_code.startswith(f"{self._COMPETITION_CODE}{self._get_season_start_year(event)}_"):
            raise ValueError("the game code does not belong to the season of the event.")

    def _get_season_end_year(self, event: Event) -> int:
        return int(event.get_event_params()["season"])

    def _get_season_start_year(self, event: Event) -> int:
        return int(event.get_event_params()["season"]) - 1

    def _parse_played(self, text: str) -> bool:
        if text not in ("true", "false"):
            raise ValueError(f"played {text!r} is not 'true' or 'false'.")
        return text == "true"

    def _parse_score(self, text) -> int | None:
        return int(text) if text is not None else None

    def _parse_scheduled_at(self, date_text, time_text) -> datetime | None:
        if date_text is None or time_text is None:
            return None
        month, day, year = date_text.replace(",", "").split()
        hour, minute = time_text.split(":")
        return datetime(int(year), self._MONTHS[month], int(day), int(hour), int(minute))
