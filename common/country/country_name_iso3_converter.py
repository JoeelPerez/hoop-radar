import country_converter

_NOT_FOUND = "NOT_FOUND"


class CountryNameToIso3Converter:

    _EXCEPTIONS_NAME_TO_ISO3 = {
        "DRC": "COD",
    }

    def __init__(self):
        self._converter = country_converter.CountryConverter()

    def get_iso3_from_name(self, country_name: str) -> str:
        if country_name in self._EXCEPTIONS_NAME_TO_ISO3:
            return self._EXCEPTIONS_NAME_TO_ISO3[country_name]
        iso3_code = self._converter.convert(country_name, to="ISO3", not_found=_NOT_FOUND)
        if iso3_code == _NOT_FOUND:
            raise ValueError(f"unknown country name: {country_name!r}")
        return iso3_code

    def get_name_from_iso3(self, iso3_code: str) -> str:
        country_name = self._converter.convert(iso3_code, src="ISO3", to="name_short", not_found=_NOT_FOUND)
        if country_name == _NOT_FOUND:
            raise ValueError(f"unknown ISO-3 code: {iso3_code!r}")
        return country_name
