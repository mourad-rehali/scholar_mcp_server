from abc import ABC, abstractmethod
from typing import List, Tuple
from app.common.types import SearchParams, UnifiedPaper

class PaperSource(ABC):
    @abstractmethod
    def get_source_name(self) -> str:
        """Returns the name of the data source."""
        pass

    @abstractmethod
    async def search_papers(self, params: SearchParams) -> Tuple[List[UnifiedPaper], int]:
        """
        Searches for papers based on the provided parameters.
        Returns a tuple of (list of papers, total results).
        """
        pass

    @abstractmethod
    async def get_paper(self, identifier: str) -> UnifiedPaper:
        """
        Retrieves a single paper by its identifier.
        """
        pass
