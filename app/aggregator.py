import asyncio
import time
from typing import List
from datetime import datetime
from app.common.types import SearchParams, UnifiedPaper, AggregatedSearchResult, ServiceStatus
from app.sources.interface import PaperSource
from app.sources.arxiv import ArxivSource
from app.sources.semanticscholar import SemanticScholarSource
from app.sources.crossref import CrossrefSource
from app.sources.scopus import ScopusSource
import re
import os

def is_doi(identifier: str) -> bool:
    """Checks if an identifier is a DOI."""
    return re.match(r"^10.\d{4,9}/[-._;()/:A-Z0-9]+$", identifier, re.IGNORECASE) is not None

def is_arxiv_id(identifier: str) -> bool:
    """Checks if an identifier is an arXiv ID."""
    return re.match(r"^\d{4}\.\d{4,5}(v\d+)?$", identifier) is not None

class ScholarAggregator:
    def __init__(self):
        self.sources: List[PaperSource] = [ArxivSource(), SemanticScholarSource(), CrossrefSource()]
        if os.getenv("SCOPUS_API_KEY"):
            self.sources.append(ScopusSource())

    async def search_papers(self, params: SearchParams) -> AggregatedSearchResult:
        start_time = time.time()

        tasks = [self._search_source(source, params) for source in self.sources]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        all_papers: List[UnifiedPaper] = []
        source_statuses: List[ServiceStatus] = []
        total_results = 0
        active_sources = 0

        for result in results:
            if isinstance(result, Exception):
                # This case is for unexpected errors during the search process itself.
                # Source-specific errors are handled within _search_source.
                # You might want to log this exception.
                continue

            papers, source_total, status = result
            source_statuses.append(status)
            if status.available:
                all_papers.extend(papers)
                total_results += source_total
                active_sources += 1

        merged_papers = self._merge_papers(all_papers)
        self._sort_papers(merged_papers, params.sort_by, params.sort_order)
        paginated_papers = merged_papers[params.offset : params.offset + params.limit]

        search_time_ms = int((time.time() - start_time) * 1000)

        return AggregatedSearchResult(
            query=params.query,
            total_sources=len(self.sources),
            active_sources=active_sources,
            total_results=total_results,
            search_time=search_time_ms,
            results=paginated_papers,
            source_status=source_statuses,
            suggestions=[],
        )

    async def _search_source(self, source: PaperSource, params: SearchParams):
        start_time = time.time()
        try:
            papers, total = await source.search_papers(params)
            end_time = time.time()
            status = ServiceStatus(
                source=source.get_source_name(),
                available=True,
                response_time=int((end_time - start_time) * 1000),
                last_check=datetime.now().isoformat(),
                message=f"Found {len(papers)} papers",
            )
            return papers, total, status
        except Exception as e:
            end_time = time.time()
            status = ServiceStatus(
                source=source.get_source_name(),
                available=False,
                response_time=int((end_time - start_time) * 1000),
                last_check=datetime.now().isoformat(),
                message=str(e),
            )
            return [], 0, status

    async def get_paper(self, identifier: str) -> UnifiedPaper:
        preferred_sources: List[str] = []
        if is_doi(identifier):
            preferred_sources = ["crossref", "semantic_scholar"]
        elif is_arxiv_id(identifier):
            preferred_sources = ["arxiv", "semantic_scholar"]

        # Attempt to get from preferred sources first
        for source_name in preferred_sources:
            for source in self.sources:
                if source.get_source_name() == source_name:
                    try:
                        return await source.get_paper(identifier)
                    except Exception:
                        continue

        # If preferred sources fail, try all sources
        for source in self.sources:
            if source.get_source_name() not in preferred_sources:
                 try:
                    return await source.get_paper(identifier)
                 except Exception:
                    continue

        return None


    def _merge_papers(self, papers: List[UnifiedPaper]) -> List[UnifiedPaper]:
        seen = set()
        merged = []
        for paper in papers:
            key = self._generate_paper_key(paper)
            if key not in seen:
                seen.add(key)
                merged.append(paper)
        return merged

    def _generate_paper_key(self, paper: UnifiedPaper) -> str:
        if paper.doi:
            return f"doi:{paper.doi.lower()}"
        if paper.title:
            normalized_title = "".join(filter(str.isalnum, paper.title)).lower()
            return f"title:{normalized_title[:50]}"
        return f"id:{paper.id}"

    def _sort_papers(self, papers: List[UnifiedPaper], sort_by: str, sort_order: str):
        reverse = sort_order == "desc"

        if sort_by == "citation_count":
            papers.sort(key=lambda p: p.citation_count or 0, reverse=reverse)
        elif sort_by == "published_date":
            papers.sort(key=lambda p: p.published_date or "", reverse=reverse)
        else:
            papers.sort(key=lambda p: p.citation_count or 0, reverse=True)
