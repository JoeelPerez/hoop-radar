from common.events.event import Event


class EventParseError(Exception):

    def __init__(self, event: Event, reason: str):
        super().__init__(f"Cannot parse {event.get_event_type()} event of {event.get_league_event()} "
                         f"with parameters {event.get_event_params()}: {reason}")
        self.event = event
        self.reason = reason
