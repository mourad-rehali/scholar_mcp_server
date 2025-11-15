import httpx
import xml.etree.ElementTree as ET
from typing import List, Tuple
from app.common.types import SearchParams, UnifiedPaper
from app.sources.interface import PaperSource

class ArxivSource(PaperSource):
    def __init__(self):
        self.base_url = "https://export.arxiv.org/api/query"

    def get_source_name(self) -> str:
        return "arxiv"

    async def search_papers(self, params: SearchParams) -> Tuple[List[UnifiedPaper], int]:
        query_parts = [f"all:{params.query}"]
        if params.author:
            query_parts.append(f"au:{params.author}")
        if params.title:
            query_parts.append(f"ti:{params.title}")

        query = " AND ".join(query_parts)

        async with httpx.AsyncClient() as client:
            response = await client.get(
                self.base_url,
                params={
                    "search_query": query,
                    "start": params.offset,
                    "max_results": params.limit,
                    "sortBy": "relevance",
                    "sortOrder": "descending",
                },
            )
            response.raise_for_status()

        return self._parse_response(response.text)

    async def get_paper(self, identifier: str) -> UnifiedPaper:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                self.base_url,
                params={"id_list": identifier},
            )
            response.raise_for_status()

        papers, _ = self._parse_response(response.text)
        if papers:
            return papers[0]
        return None

    def _parse_response(self, xml_data: str) -> Tuple[List[UnifiedPaper], int]:
        root = ET.fromstring(xml_data)
        papers = []

        # Namespace for Atom feed
        ns = {"atom": "http://www.w3.org/2005/Atom"}

        total_results_elem = root.find("atom:totalResults", ns)
        total_results = int(total_results_elem.text) if total_results_elem is not None else 0

        for entry in root.findall("atom:entry", ns):
            paper_id_elem = entry.find("atom:id", ns)
            paper_id = paper_id_elem.text.split("/")[-1] if paper_id_elem is not None else ""

            title_elem = entry.find("atom:title", ns)
            title = title_elem.text.strip() if title_elem is not None else ""

            summary_elem = entry.find("atom:summary", ns)
            abstract = summary_elem.text.strip() if summary_elem is not None else ""

            authors = [author.find("atom:name", ns).text for author in entry.findall("atom:author", ns)]

            published_elem = entry.find("atom:published", ns)
            published_date = published_elem.text if published_elem is not None else ""

            categories = [category.attrib["term"] for category in entry.findall("atom:category", ns)]

            pdf_url = ""
            for link in entry.findall("atom:link", ns):
                if link.attrib.get("title") == "pdf":
                    pdf_url = link.attrib.get("href")

            # Correctly handle the DOI namespace
            ns_dc = {"dc": "http://purl.org/dc/elements/1.1/"}
            doi_elem = entry.find("dc:doi", ns_dc)
            doi = doi_elem.text if doi_elem is not None else ""

            papers.append(
                UnifiedPaper(
                    id=paper_id,
                    doi=doi,
                    title=title,
                    abstract=abstract,
                    authors=authors,
                    published_date=published_date,
                    categories=categories,
                    url=f"https://arxiv.org/abs/{paper_id}",
                    pdf_url=pdf_url,
                    is_open_access=True,
                    type="preprint",
                    source=self.get_source_name(),
                    external_ids={"arxiv": paper_id, "doi": doi},
                )
            )

        return papers, total_results
