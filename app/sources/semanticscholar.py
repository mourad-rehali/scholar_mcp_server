import httpx
import asyncio
from typing import List, Tuple
from app.common.types import SearchParams, UnifiedPaper
from app.sources.interface import PaperSource

class SemanticScholarSource(PaperSource):
    def __init__(self):
        self.base_url = "https://api.semanticscholar.org/graph/v1"

    def get_source_name(self) -> str:
        return "semantic_scholar"

    async def search_papers(self, params: SearchParams) -> Tuple[List[UnifiedPaper], int]:
        await asyncio.sleep(1) # Add a delay to avoid rate limiting
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/paper/search",
                params={
                    "query": params.query,
                    "offset": params.offset,
                    "limit": params.limit,
                    "fields": "title,abstract,authors,year,journal,publicationVenue,url,externalIds,isOpenAccess,citationCount",
                },
            )
            response.raise_for_status()

        data = response.json()
        papers = [self._to_unified_paper(item) for item in data.get("data", [])]
        total_results = data.get("total", 0)

        return papers, total_results

    async def get_paper(self, identifier: str) -> UnifiedPaper:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/paper/{identifier}",
                params={
                    "fields": "title,abstract,authors,year,journal,publicationVenue,url,externalIds,isOpenAccess,citationCount",
                }
            )
            response.raise_for_status()

        data = response.json()
        return self._to_unified_paper(data)

    def _to_unified_paper(self, item: dict) -> UnifiedPaper:
        external_ids = {k: str(v) for k, v in item.get("externalIds", {}).items()}
        return UnifiedPaper(
            id=item.get("paperId"),
            doi=item.get("externalIds", {}).get("DOI"),
            title=item.get("title"),
            abstract=item.get("abstract"),
            authors=[author["name"] for author in item.get("authors", [])],
            journal=item.get("journal", {}).get("name") if item.get("journal") else None,
            published_date=str(item.get("year")),
            url=item.get("url"),
            is_open_access=item.get("isOpenAccess", False),
            citation_count=item.get("citationCount"),
            source=self.get_source_name(),
            external_ids=external_ids,
        )
