from pydantic import BaseModel
from typing import List, Optional, Dict, Any

class UnifiedPaper(BaseModel):
    # Basic Information
    id: Optional[str] = None
    doi: Optional[str] = None
    title: Optional[str] = None
    abstract: Optional[str] = None
    authors: List[str] = []

    # Publication Information
    journal: Optional[str] = None
    publisher: Optional[str] = None
    published_date: Optional[str] = None
    volume: Optional[str] = None
    issue: Optional[str] = None
    pages: Optional[str] = None

    # Classification and Topics
    categories: List[str] = []
    keywords: List[str] = []
    language: Optional[str] = None

    # Citations and Influence
    citation_count: Optional[int] = None
    read_count: Optional[int] = None

    # Links and Access
    url: Optional[str] = None
    pdf_url: Optional[str] = None
    is_open_access: bool = False

    # Additional Information
    type: Optional[str] = None
    source: Optional[str] = None
    external_ids: Dict[str, str] = {}
    metadata: Dict[str, Any] = {}

class SearchParams(BaseModel):
    # Basic Search Parameters
    query: str
    offset: int = 0
    limit: int = 10

    # Filter Parameters
    author: Optional[str] = None
    title: Optional[str] = None
    abstract: Optional[str] = None
    journal: Optional[str] = None
    publisher: Optional[str] = None
    year: Optional[str] = None
    year_range: Optional[str] = None
    language: Optional[str] = None
    type: Optional[str] = None
    categories: List[str] = []

    # Sorting Parameters
    sort_by: Optional[str] = None
    sort_order: Optional[str] = None

    # Advanced Parameters
    open_access_only: bool = False
    min_citations: Optional[int] = None
    fields: List[str] = []

class ServiceStatus(BaseModel):
    source: str
    available: bool
    response_time: int  # in milliseconds
    last_check: str
    message: str

class SearchHint(BaseModel):
    query: str
    type: str
    confidence: float
    description: str

class AggregatedSearchResult(BaseModel):
    query: str
    total_sources: int
    active_sources: int
    total_results: int
    search_time: int  # in milliseconds
    results: List[UnifiedPaper]
    source_status: List[ServiceStatus]
    suggestions: List[SearchHint]
