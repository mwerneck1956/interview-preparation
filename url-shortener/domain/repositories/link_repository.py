from abc import ABC, abstractmethod

from domain.entities.link import Link
from domain.exceptions import LinkRepositoryError as LinkRepositoryError


class LinkRepository(ABC):
    @abstractmethod
    def save(self, link: Link) -> None:
        pass
