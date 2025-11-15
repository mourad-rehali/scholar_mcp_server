import httpx
from typing import List, Tuple
from app.common.types import SearchParams, UnifiedPaper
from app.sources.interface import PaperSource

class CrossrefSource(PaperSource):
    def __init__(self):
        self.base_url = "https://api.crossref.org"

    def get_source_name(self) -> str:
        return "crossref"

    async def search_papers(self, params: SearchParams) -> Tuple[List[UnifiedPaper], int]:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/works",
                params={
                    "query.bibliographic": params.query,
                    "rows": params.limit,
                    "offset": params.offset,
                },
            )
            response.raise_for_status()

        data = response.json()
        items = data.get("message", {}).get("items", [])
        papers = [self._to_unified_paper(item) for item in items]
        total_results = data.get("message", {}).get("total-results", 0)

        return papers, total_results

    async def get_paper(self, identifier: str) -> UnifiedPaper:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{self.base_url}/works/{identifier}")
            response.raise_for_status()

        data = response.json()
        return self._to_unified_paper(data.get("message", {}))

    def _to_unified_paper(self, item: dict) -> UnifiedPaper:
        authors = [f"{author.get('given', '')} {author.get('family', '')}".strip() for author in item.get("author", [])]

        journal = None
        if "container-title" in item and item["container-title"]:
            journal = item["container-title"][0]

        published_date = None
        if "published-print" in item and "date-parts" in item["published-print"] and item["published-print"]["date-parts"]:
            published_date = "-".join(map(str, item["published-print"]["date-parts"][0]))

        return UnifiedPaper(
            id=item.get("DOI"),
            doi=item.get("DOI"),
            title=item.get("title", [""])[0],
            abstract=item.get("abstract"),
            authors=authors,
            journal=journal,
            published_date=published_date,
            url=item.get("URL"),
            source=self.get_source_name(),
            citation_count=item.get("is-referenced-by-count"),
        )
