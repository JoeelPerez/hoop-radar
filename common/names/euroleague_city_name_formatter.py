class EuroleagueCityNameFormatter:

    _WORD_SEPARATOR = " "
    _HYPHEN = "-"
    _APOSTROPHE = "'"

    def capitalize_city_name(self, city_name: str) -> str:
        return self._WORD_SEPARATOR.join(self._capitalize_word(word) for word in city_name.split(self._WORD_SEPARATOR))

    def _capitalize_word(self, word: str) -> str:
        return self._HYPHEN.join(
            self._APOSTROPHE.join(segment.capitalize() for segment in hyphen_part.split(self._APOSTROPHE))
            for hyphen_part in word.split(self._HYPHEN))
