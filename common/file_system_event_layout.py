import re
from pathlib import Path
from typing import NamedTuple

from common.events.event import Event


class _ParsedFileName(NamedTuple):
    file_base: str
    timestamp: int


class FileSystemEventLayout:

    PARAMETERS_ORDER = ("season", "team_id", "player_id", "game_code")

    _INVALID_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
    _RESERVED_NAMES = {"CON", "PRN", "AUX", "NUL",
                       *(f"COM{i}" for i in range(1, 10)),
                       *(f"LPT{i}" for i in range(1, 10))}

    _TIMESTAMP_SEPARATOR = "_"

    def __init__(self, root):
        self.root = Path(root).resolve()

    def build_event_path(self, event: Event):
        param_segments = self._build_param_segments(event.get_event_params())
        return (self._build_folder(event.get_league_event(), event.get_event_type(), param_segments[:-1]) /
                self._build_file_name(param_segments, event.get_league_event(), event.get_event_date()))

    def find_event_files(self, league, event_type, event_params):
        param_segments = self._build_param_segments(event_params)
        directory = self._build_folder(league, event_type, param_segments[:-1])
        file_base = self._build_file_base(league, param_segments)
        return [path for path, parsed_name in self._list_event_files(directory) if parsed_name.file_base == file_base]

    def find_files_in_folder(self, league, event_type, folder_params):
        directory = self._build_folder(league, event_type, self._build_param_segments(folder_params))
        return {parsed_name.file_base for _, parsed_name in self._list_event_files(directory)}

    def sort_event_files(self, files: list[Path]):
        return sorted(files, key=self.get_file_timestamp)

    def get_file_timestamp(self, file: Path):
        parsed = self._parse_file_name(file.name)
        if parsed is None:
            raise ValueError(f"Not an event file name: {file.name!r}")
        return parsed.timestamp

    def to_timestamp(self, event_date: float):
        return int(event_date * 1000)

    def _build_file_name(self, param_segments, league, event_date):
        file_base = self._build_file_base(league, param_segments)
        return f"{file_base}{self._TIMESTAMP_SEPARATOR}{self.to_timestamp(event_date)}{Event.FILE_EXTENSION}"

    def _parse_file_name(self, file_name: str):
        if not file_name.endswith(Event.FILE_EXTENSION):
            return None
        name_without_extension = file_name[:len(file_name) - len(Event.FILE_EXTENSION)]
        file_base, separator, timestamp = name_without_extension.rpartition(self._TIMESTAMP_SEPARATOR)
        if not (separator and file_base and self._is_ascii_number(timestamp)):
            return None
        return _ParsedFileName(file_base, int(timestamp))

    def _list_event_files(self, directory: Path):
        if not directory.is_dir():
            return []
        return [(path, parsed_name) for path in directory.iterdir()
                if path.is_file() and (parsed_name := self._parse_file_name(path.name)) is not None]

    def _is_ascii_number(self, text: str):
        return text.isascii() and text.isdigit()

    def _build_file_base(self, league, param_segments):
        return param_segments[-1] if param_segments else league

    def _build_folder(self, league, event_type, folder_segments):
        for segment in (league, event_type):
            self._validate_segment(segment)
        return self.root.joinpath(league, event_type, *folder_segments)

    def _build_param_segments(self, event_params):
        self._validate_params(event_params)
        param_segments = [f"{event_params[name]}" for name in self.PARAMETERS_ORDER if name in event_params]
        for segment in param_segments:
            self._validate_segment(segment)
        return param_segments

    def _validate_params(self, event_params):
        unknown = set(event_params) - set(self.PARAMETERS_ORDER)
        if unknown:
            raise ValueError(
                f"Parameters without a defined position: {sorted(unknown)}.")

    def _validate_segment(self, segment: str):
        stem = segment.split(".")[0].upper()
        if (not segment
                or segment in (".", "..")
                or self._INVALID_CHARS.search(segment)
                or segment.endswith((" ", "."))
                or stem in self._RESERVED_NAMES):
            raise ValueError(f"Invalid segment for the file system: "
                             f"{segment!r}")
