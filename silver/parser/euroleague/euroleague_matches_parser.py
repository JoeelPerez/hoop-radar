from datetime import date, time

from common.events.event import Event
from common.id_mappers.euroleague_id_mapper import EuroleagueIdMapper
from common.reader.xml_element_reader import XmlElementReader
from deserialization.parser.error.event_parse_error import EventParseError
from model.match import Match
from model.phase import Phase
from silver.parser.interfaces.matches_parser import MatchesParser


class EuroleagueMatchesParser(MatchesParser):

    _ROOT_XML_TAG = "results"
    _GAMES_XML_TAG = "game"
    _ROUND_XML_TAG = "round"
    _MATCHDAY_XML_TAG = "gameday"
    _DATE_XML_TAG = "date"
    _TIME_XML_TAG = "time"
    _GAME_CODE_XML_TAG = "gamecode"
    _GROUP_XML_TAG = "group"
    _HOME_CODE_XML_TAG = "homecode"
    _HOME_SCORE_XML_TAG = "homescore"
    _AWAY_CODE_XML_TAG = "awaycode"
    _AWAY_SCORE_XML_TAG = "awayscore"
    _PLAYED_XML_TAG = "played"
    _PLAYED_TEXT = "true"
    _NOT_PLAYED_TEXT = "false"
    _PHASES = {"RS": Phase.REGULAR_SEASON, "PO": Phase.PLAYOFFS, "PI": Phase.PLAY_IN, "FF": Phase.FINAL_FOUR}
    _MONTHS = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
               "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}
    _ID_MAPPER = EuroleagueIdMapper()

    def parse_event(self, event: Event) -> list[Match]:
        games_xml_readers = self._get_root_xml_reader(event).children_on_tag(self._GAMES_XML_TAG)
        season_end_year = int(event.get_event_params()["season"])
        matches = []
        for game_xml_reader in games_xml_readers:
            try:
                if self._has_been_played(game_xml_reader):
                    matches.append(self._parse_match(game_xml_reader, season_end_year))
            except ValueError as error:
                game_code = game_xml_reader.optional_text_on_tag(self._GAME_CODE_XML_TAG) or "<unknown>"
                raise EventParseError(event, f"game {game_code}: {error!r}") from error
        return matches

    def _get_root_xml_reader(self, event: Event) -> XmlElementReader:
        root_xml_reader = XmlElementReader.parse(event.event_string)
        if root_xml_reader.tag != self._ROOT_XML_TAG:
            raise EventParseError(event, f"the root element is {root_xml_reader.tag!r}, expected {self._ROOT_XML_TAG!r}.")
        return root_xml_reader

    def _has_been_played(self, game_xml_reader: XmlElementReader) -> bool:
        played_text = game_xml_reader.text_on_tag(self._PLAYED_XML_TAG)
        if played_text not in (self._PLAYED_TEXT, self._NOT_PLAYED_TEXT):
            raise ValueError(f"unexpected value of {self._PLAYED_XML_TAG}: {played_text!r}.")
        return played_text == self._PLAYED_TEXT

    def _parse_match(self, game_xml_reader: XmlElementReader, season_end_year: int) -> Match:
        match_id = self._ID_MAPPER.get_generic_match_id(game_xml_reader.text_on_tag(self._GAME_CODE_XML_TAG))
        if match_id.season_end_year != season_end_year:
            raise ValueError("the game code does not belong to the season of the event.")
        return self._build_match(
            match_id=match_id,
            phase=self._get_phase(game_xml_reader.text_on_tag(self._ROUND_XML_TAG)),
            match_date=self._get_date(game_xml_reader.text_on_tag(self._DATE_XML_TAG)),
            home_team_id=self._ID_MAPPER.get_generic_team_id(game_xml_reader.text_on_tag(self._HOME_CODE_XML_TAG)),
            away_team_id=self._ID_MAPPER.get_generic_team_id(game_xml_reader.text_on_tag(self._AWAY_CODE_XML_TAG)),
            home_score=int(game_xml_reader.text_on_tag(self._HOME_SCORE_XML_TAG)),
            away_score=int(game_xml_reader.text_on_tag(self._AWAY_SCORE_XML_TAG)),
            round_label=game_xml_reader.optional_text_on_tag(self._GROUP_XML_TAG),
            matchday=int(game_xml_reader.text_on_tag(self._MATCHDAY_XML_TAG)),
            local_tipoff_time=self._get_time(game_xml_reader.optional_text_on_tag(self._TIME_XML_TAG)))

    def _get_phase(self, round_code: str) -> Phase:
        if round_code not in self._PHASES:
            raise ValueError(f"unknown round: {round_code!r}.")
        return self._PHASES[round_code]

    def _get_date(self, date_text: str) -> date:
        month_text, day_text, year_text = date_text.replace(",", "").split(" ")
        if month_text not in self._MONTHS:
            raise ValueError(f"unknown month: {month_text!r}.")
        return date(int(year_text), self._MONTHS[month_text], int(day_text))

    def _get_time(self, time_text: str | None) -> time | None:
        return None if time_text is None else time.fromisoformat(time_text)
