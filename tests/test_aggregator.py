import pytest
from app.aggregator import ScholarAggregator, is_doi, is_arxiv_id
from app.common.types import UnifiedPaper

def test_merge_papers_deduplication():
    aggregator = ScholarAggregator()
    papers = [
        UnifiedPaper(doi="10.1234/1", title="Paper A"),
        UnifiedPaper(doi="10.1234/1", title="Paper A Duplicate"), # Duplicate DOI
        UnifiedPaper(doi="10.1234/2", title="Paper B"),
        UnifiedPaper(title="paper c", doi=None), # Same title, different case
        UnifiedPaper(title="Paper C", doi=None),
    ]

    merged = aggregator._merge_papers(papers)

    assert len(merged) == 3
    assert merged[0].title == "Paper A"
    assert merged[1].title == "Paper B"
    assert merged[2].title == "paper c"

def test_generate_paper_key():
    aggregator = ScholarAggregator()

    # Test with DOI
    paper_with_doi = UnifiedPaper(doi="10.1234/xyz", title="Some Title")
    assert aggregator._generate_paper_key(paper_with_doi) == "doi:10.1234/xyz"

    # Test with title
    paper_with_title = UnifiedPaper(title="  My Paper Title!  ", doi=None)
    assert aggregator._generate_paper_key(paper_with_title) == "title:mypapertitle"

    # Test with ID
    paper_with_id = UnifiedPaper(id="arxiv:12345", doi=None, title=None)
    assert aggregator._generate_paper_key(paper_with_id) == "id:arxiv:12345"

def test_identifier_type_checking():
    # Test DOI validation
    assert is_doi("10.1038/nature12373") == True
    assert is_doi("not-a-doi") == False
    assert is_doi("10.1234/XYZ") == True

    # Test arXiv ID validation
    assert is_arxiv_id("2301.07041") == True
    assert is_arxiv_id("1234.56789v2") == True
    assert is_arxiv_id("not-an-arxiv-id") == False
    assert is_arxiv_id("2301.07041v") == False
