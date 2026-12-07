import json

from common.country.country_name_iso3_converter import CountryNameToIso3Converter
from common.events.event import Event
from common.id_mappers.euroleague_id_mapper import EuroleagueIdMapper
from common.names.euroleague_city_name_formatter import EuroleagueCityNameFormatter
from deserialization.parser.error.event_parse_error import EventParseError
from silver.parser.interfaces.team_info_parser import TeamInfoParser
from model.team import Team


class EuroleagueTeamInfoParser(TeamInfoParser):

    _ID_MAPPER = EuroleagueIdMapper()
    _COUNTRY_CONVERTER = CountryNameToIso3Converter()
    _CITY_NAME_FORMATTER = EuroleagueCityNameFormatter()

    def parse_event(self, event: Event) -> Team:
        try:
            team_information = json.loads(event.event_string)
            self._ensure_information_belongs_to_team(team_information["code"], event.get_event_params()["team_id"])
            venue = team_information["venue"]
            return self._build_team(
                team_id=self._ID_MAPPER.get_generic_team_id(team_information["code"]),
                name=team_information["name"],
                short_name=team_information["alias"],
                abbreviation=team_information["code"],
                city=self._CITY_NAME_FORMATTER.capitalize_city_name(team_information["city"]),
                country=self._COUNTRY_CONVERTER.get_iso3_from_name(team_information["country"]["name"]),
                snapshot_date=self._get_snapshot_date(event),
                arena_name=self._text_or_none(venue["name"]),
                arena_capacity=venue["capacity"],
                arena_address=self._text_or_none(venue["address"]),
                website=self._text_or_none(team_information["website"]),
                president=self._text_or_none(team_information["president"]))
        except (ValueError, KeyError, TypeError, IndexError) as error:
            raise EventParseError(event, repr(error)) from error
