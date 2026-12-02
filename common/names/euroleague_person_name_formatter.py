class EuroleaguePersonNameFormatter:

    _NAME_SEPARATOR = ","
    _SEGMENTS_KEPT_IN_CAPITALS = ("II", "III", "IV", "AJ", "CJ", "DJ", "JJ", "KJ", "PJ", "RJ", "TJ")
    _SCOTTISH_PREFIX = "MC"

    def get_given_name_and_surname(self, surname_and_given_name: str) -> tuple[str, str]:
        surname, given_name = (part.strip() for part in surname_and_given_name.split(self._NAME_SEPARATOR))
        return self.capitalize_name(given_name), self.capitalize_name(surname)

    def get_full_name(self, surname_and_given_name: str) -> str:
        given_name, surname = self.get_given_name_and_surname(surname_and_given_name)
        return f"{given_name} {surname}"

    def capitalize_name(self, name: str) -> str:
        return " ".join(self._capitalize_word(word) for word in name.split(" "))

    def _capitalize_word(self, word: str) -> str:
        return "-".join(
            "'".join(self._capitalize_segment(segment) for segment in hyphen_part.split("'"))
            for hyphen_part in word.split("-"))

    def _capitalize_segment(self, segment: str) -> str:
        if segment in self._SEGMENTS_KEPT_IN_CAPITALS:
            return segment
        if segment.startswith(self._SCOTTISH_PREFIX) and len(segment) > len(self._SCOTTISH_PREFIX):
            return "Mc" + segment[len(self._SCOTTISH_PREFIX):].capitalize()
        return segment.capitalize()
