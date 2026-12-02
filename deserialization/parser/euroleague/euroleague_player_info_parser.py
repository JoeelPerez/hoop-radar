import json
from datetime import date, datetime

from common.country.country_name_iso3_converter import CountryNameToIso3Converter
from common.events.event import Event
from common.id_mappers.euroleague_id_mapper import EuroleagueIdMapper
from deserialization.parser.error.event_parse_error import EventParseError
from deserialization.parser.interfaces.player_info_parser import PlayerInfoParser
from model.player import Player


class EuroleaguePlayerInfoParser(PlayerInfoParser):

    _NAME_SEPARATOR = ","
    _ROMAN_NUMERAL_SUFFIXES = ("II", "III", "IV")
    _SCOTTISH_PREFIX = "MC"
    _ID_MAPPER = EuroleagueIdMapper()
    _COUNTRY_CONVERTER = CountryNameToIso3Converter()

    def parse_event(self, event: Event) -> Player:
        try:
            player_information = json.loads(event.event_string)
            player_code = player_information["code"]
            self._ensure_information_belongs_to_player(player_code, event.get_event_params()["player_id"])
            if player_information["isReferee"]:
                raise ValueError(f"the information belongs to a referee: {player_code!r}.")
            first_name, last_name = self._get_names(player_information["name"])
            return self._build_player(
                player_id=self._ID_MAPPER.get_generic_player_id(player_code),
                first_name=first_name,
                last_name=last_name,
                display_name=f"{first_name} {last_name}",
                birth_date=self._get_birth_date(player_information["birthDate"]),
                birth_country=self._get_country(player_information["birthCountry"]),
                snapshot_date=self._get_snapshot_date(event),
                nationality=self._get_country(player_information["country"]),
                legal_first_name=self._capitalize_name(player_information["passportName"]),
                legal_last_name=self._capitalize_name(player_information["passportSurname"]),
                height_centimeters=self._measure_or_none(player_information["height"]),
                weight_kilograms=self._measure_or_none(player_information["weight"]))
        except (ValueError, KeyError, TypeError, IndexError) as error:
            raise EventParseError(event, repr(error)) from error

    def _get_names(self, surname_and_given_name: str) -> tuple[str, str]:
        surname, given_name = (part.strip() for part in surname_and_given_name.split(self._NAME_SEPARATOR))
        return self._capitalize_name(given_name), self._capitalize_name(surname)

    def _capitalize_name(self, name: str) -> str:
        return " ".join(self._capitalize_word(word) for word in name.split(" "))

    def _capitalize_word(self, word: str) -> str:
        return "-".join(
            "'".join(self._capitalize_segment(segment) for segment in hyphen_part.split("'"))
            for hyphen_part in word.split("-"))

    def _capitalize_segment(self, segment: str) -> str:
        if segment in self._ROMAN_NUMERAL_SUFFIXES:
            return segment
        if segment.startswith(self._SCOTTISH_PREFIX) and len(segment) > len(self._SCOTTISH_PREFIX):
            return "Mc" + segment[len(self._SCOTTISH_PREFIX):].capitalize()
        return segment.capitalize()

    def _get_birth_date(self, birth_timestamp: str) -> date:
        return datetime.fromisoformat(birth_timestamp).date()

    def _get_country(self, country: dict) -> str:
        return self._COUNTRY_CONVERTER.get_iso3_from_name(country["name"])

    def _measure_or_none(self, measure: int) -> float | None:
        return float(measure) if measure else None
