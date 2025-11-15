import httpx
import os
from typing import List, Tuple
from app.common.types import SearchParams, UnifiedPaper
from app.sources.interface import PaperSource

class ScopusSource(PaperSource):
    def __init__(self):
        self.base_url = "https://api.elsevier.com/content/search/scopus"
        self.api_key = os.getenv("SCOPUS_API_KEY")

    def get_source_name(self) -> str:
        return "scopus"

    async def search_papers(self, params: SearchParams) -> Tuple[List[UnifiedPaper], int]:
        if not self.api_key:
            return [], 0

        async with httpx.AsyncClient() as client:
            response = await client.get(
                self.base_url,
                params={
                    "query": params.query,
                    "start": params.offset,
                    "count": params.limit,
                    "apiKey": self.api_key,
                    "httpAccept": "application/json",
                },
            )
            response.raise_for_status()

        data = response.json()
        entries = data.get("search-results", {}).get("entry", [])
        papers = [self._to_unified_paper(entry) for entry in entries]
        total_results = int(data.get("search-results", {}).get("opensearch:totalResults", 0))

        return papers, total_results

    async def get_paper(self, identifier: str) -> UnifiedPaper:
        if not self.api_key:
            return None

        # The Scopus API uses a specific format for DOI queries
        query = f"DOI({identifier})"

        async with httpx.AsyncClient() as client:
            response = await client.get(
                self.base_url,
                params={
                    "query": query,
                    "apiKey": self.api_key,
                    "httpAccept": "application/json",
                }
            )
            response.raise_for_status()

        data = response.json()
        entries = data.get("search-results", {}).get("entry", [])
        if entries:
            return self._to_unified_paper(entries[0])
        return None

    def _to_unified_paper(self, item: dict) -> UnifiedPaper:
        return UnifiedPaper(
            id=item.get("dc:identifier", "").replace("SCOPUS_ID:", ""),
            doi=item.get("prism:doi"),
            title=item.get("dc:title"),
            abstract=item.get("dc:description"),
            authors=[author["authname"] for author in item.get("author", [])],
            journal=item.get("prism:publicationName"),
            published_date=item.get("prism:coverDate"),
            url=item.get("link", [{}])[0].get("@href"),
            source=self.get_source_name(),
            citation_count=int(item.get("citedby-count", 0)),
        )
