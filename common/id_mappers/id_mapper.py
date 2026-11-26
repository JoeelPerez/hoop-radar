from abc import ABC, abstractmethod


class IdMapper(ABC):

    @abstractmethod
    def get_generic_id(self, league_id):
        pass

    @abstractmethod
    def get_league_id(self, generic_id):
        pass