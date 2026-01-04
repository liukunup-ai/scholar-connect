import xml.etree.ElementTree as ET
from datetime import datetime
from enum import Enum

import httpx
from pydantic import BaseModel


class ArxivAuthor(BaseModel):
    name: str
    affiliation: str | None = None


class ArxivPaper(BaseModel):
    id: str
    title: str
    summary: str
    published: datetime
    updated: datetime
    authors: list[ArxivAuthor]
    pdf_url: str | None = None
    html_url: str
    categories: list[str] = []
    primary_category: str | None = None
    comment: str | None = None
    journal_ref: str | None = None
    doi_url: str | None = None


class ArxivSearchResponse(BaseModel):
    total_results: int
    start_index: int
    items_per_page: int
    papers: list[ArxivPaper]


class SortBy(str, Enum):
    RELEVANCE = "relevance"
    LAST_UPDATED_DATE = "lastUpdatedDate"
    SUBMITTED_DATE = "submittedDate"


class SortOrder(str, Enum):
    ASCENDING = "ascending"
    DESCENDING = "descending"


class ArxivDomain(str, Enum):
    CS = "cs"
    MATH = "math"
    PHYSICS = "physics"
    Q_BIO = "q-bio"
    Q_FIN = "q-fin"
    STAT = "stat"
    EESS = "eess"
    ECON = "econ"


class ArxivClient:
    BASE_URL = "https://export.arxiv.org/api/query"
    # Atom namespace
    NS = {
        "atom": "http://www.w3.org/2005/Atom",
        "opensearch": "http://a9.com/-/spec/opensearch/1.1/",
        "arxiv": "http://arxiv.org/schemas/atom",
    }

    def __init__(self, timeout: int = 60):
        self.timeout = timeout

    def search(
        self,
        query: str = "",
        id_list: list[str] = [],
        start: int = 0,
        max_results: int = 10,
        sort_by: SortBy = SortBy.RELEVANCE,
        sort_order: SortOrder = SortOrder.DESCENDING,
    ) -> ArxivSearchResponse:
        """
        Search arXiv papers.

        Args:
            query: Search query (e.g., "ti:transformer")
            id_list: List of arXiv IDs to retrieve
            start: Start index (0-based)
            max_results: Maximum number of results to return
            sort_by: Sort by criterion
            sort_order: Sort order

        Returns:
            ArxivSearchResponse object containing pagination info and papers
        """
        params = {
            "search_query": query,
            "id_list": ",".join(id_list),
            "start": start,
            "max_results": max_results,
            "sortBy": sort_by.value,
            "sortOrder": sort_order.value,
        }

        try:
            with httpx.Client(timeout=self.timeout, follow_redirects=True) as client:
                response = client.get(self.BASE_URL, params=params)
                response.raise_for_status()
                return self._parse_response(response.text)
        except httpx.RequestError as e:
            print(f"An error occurred while requesting {e.request.url!r}.")
            raise
        except httpx.HTTPStatusError as e:
            print(
                f"Error response {e.response.status_code} while requesting {e.request.url!r}."
            )
            raise
        except Exception as e:
            print(f"An unexpected error occurred: {e}")
            raise

    async def search_async(
        self,
        query: str = "",
        id_list: list[str] = [],
        start: int = 0,
        max_results: int = 10,
        sort_by: SortBy = SortBy.RELEVANCE,
        sort_order: SortOrder = SortOrder.DESCENDING,
    ) -> ArxivSearchResponse:
        """
        Search arXiv papers asynchronously.

        Args:
            query: Search query (e.g., "ti:transformer")
            id_list: List of arXiv IDs to retrieve
            start: Start index (0-based)
            max_results: Maximum number of results to return
            sort_by: Sort by criterion
            sort_order: Sort order

        Returns:
            ArxivSearchResponse object containing pagination info and papers
        """
        params = {
            "search_query": query,
            "id_list": ",".join(id_list),
            "start": start,
            "max_results": max_results,
            "sortBy": sort_by.value,
            "sortOrder": sort_order.value,
        }

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout, follow_redirects=True
            ) as client:
                response = await client.get(self.BASE_URL, params=params)
                response.raise_for_status()
                return self._parse_response(response.text)
        except httpx.RequestError as e:
            print(f"An error occurred while requesting {e.request.url!r}.")
            raise
        except httpx.HTTPStatusError as e:
            print(
                f"Error response {e.response.status_code} while requesting {e.request.url!r}."
            )
            raise
        except Exception as e:
            print(f"An unexpected error occurred: {e}")
            raise

    def _parse_response(self, xml_content: str) -> ArxivSearchResponse:
        root = ET.fromstring(xml_content)

        # Check for errors
        # Errors are returned as a single entry with title "Error"
        entries = root.findall("atom:entry", self.NS)
        if len(entries) == 1:
            title_elem = entries[0].find("atom:title", self.NS)
            if title_elem is not None and title_elem.text == "Error":
                summary_elem = entries[0].find("atom:summary", self.NS)
                error_msg = (
                    summary_elem.text
                    if summary_elem is not None
                    else "Unknown error from arXiv API"
                )
                raise Exception(f"arXiv API Error: {error_msg}")

        total_results_elem = root.find("opensearch:totalResults", self.NS)
        start_index_elem = root.find("opensearch:startIndex", self.NS)
        items_per_page_elem = root.find("opensearch:itemsPerPage", self.NS)

        total_results = (
            int(total_results_elem.text) if total_results_elem is not None else 0
        )
        start_index = int(start_index_elem.text) if start_index_elem is not None else 0
        items_per_page = (
            int(items_per_page_elem.text) if items_per_page_elem is not None else 0
        )

        papers = []

        for entry in entries:
            paper = self._parse_entry(entry)
            if paper:
                papers.append(paper)

        return ArxivSearchResponse(
            total_results=total_results,
            start_index=start_index,
            items_per_page=items_per_page,
            papers=papers,
        )

    def _parse_entry(self, entry: ET.Element) -> ArxivPaper | None:
        try:
            # Extract basic fields
            id_text = entry.find("atom:id", self.NS).text
            title = entry.find("atom:title", self.NS).text.strip().replace("\n", " ")
            summary = entry.find("atom:summary", self.NS).text.strip()
            published_str = entry.find("atom:published", self.NS).text
            updated_str = entry.find("atom:updated", self.NS).text

            # Parse dates
            published = datetime.fromisoformat(published_str.replace("Z", "+00:00"))
            updated = datetime.fromisoformat(updated_str.replace("Z", "+00:00"))

            # Extract authors
            authors = []
            for author in entry.findall("atom:author", self.NS):
                name = author.find("atom:name", self.NS).text
                affiliation_elem = author.find("arxiv:affiliation", self.NS)
                affiliation = (
                    affiliation_elem.text if affiliation_elem is not None else None
                )
                authors.append(ArxivAuthor(name=name, affiliation=affiliation))

            # Extract links
            pdf_url = None
            html_url = id_text  # Default to ID as HTML URL
            doi_url = None

            for link in entry.findall("atom:link", self.NS):
                href = link.attrib.get("href")
                rel = link.attrib.get("rel")
                title_attr = link.attrib.get("title")
                type_attr = link.attrib.get("type")

                if title_attr == "pdf" or type_attr == "application/pdf":
                    pdf_url = href
                elif rel == "alternate" and type_attr == "text/html":
                    html_url = href
                elif title_attr == "doi":
                    doi_url = href

            # Extract categories
            categories = []
            for category in entry.findall("atom:category", self.NS):
                term = category.attrib.get("term")
                if term:
                    categories.append(term)

            # Extract arxiv specific fields
            primary_category_elem = entry.find("arxiv:primary_category", self.NS)
            primary_category = (
                primary_category_elem.attrib.get("term")
                if primary_category_elem is not None
                else None
            )

            comment_elem = entry.find("arxiv:comment", self.NS)
            comment = comment_elem.text if comment_elem is not None else None

            journal_ref_elem = entry.find("arxiv:journal_ref", self.NS)
            journal_ref = (
                journal_ref_elem.text if journal_ref_elem is not None else None
            )

            doi_elem = entry.find("arxiv:doi", self.NS)
            doi = doi_elem.text if doi_elem is not None else None
            if not doi_url and doi:
                doi_url = f"https://doi.org/{doi}"

            return ArxivPaper(
                id=id_text,
                title=title,
                summary=summary,
                published=published,
                updated=updated,
                authors=authors,
                pdf_url=pdf_url,
                html_url=html_url,
                categories=categories,
                primary_category=primary_category,
                comment=comment,
                journal_ref=journal_ref,
                doi_url=doi_url,
            )
        except Exception as e:
            print(f"Error parsing entry: {e}")
            return None


if __name__ == "__main__":
    # Test the implementation
    client = ArxivClient()
    # Test search with query
    print("Testing search with query...")
    response = client.search(
        query="ti:transformer", max_results=2, sort_by=SortBy.SUBMITTED_DATE
    )

    print(f"Total Results: {response.total_results}")
    print(f"Start Index: {response.start_index}")
    print(f"Items Per Page: {response.items_per_page}")
    print("-" * 50)

    for paper in response.papers:
        print(f"Title: {paper.title}")
        print(
            f"Authors: {', '.join([f'{a.name} ({a.affiliation})' if a.affiliation else a.name for a in paper.authors])}"
        )
        print(f"PDF: {paper.pdf_url}")
        if paper.journal_ref:
            print(f"Journal: {paper.journal_ref}")
        if paper.comment:
            print(f"Comment: {paper.comment}")
        print("-" * 50)

    # Test search with ID list
    print("\nTesting search with ID list...")
    response_ids = client.search(id_list=["2103.00020", "1706.03762"])
    for paper in response_ids.papers:
        print(f"Title: {paper.title}")
        print(f"ID: {paper.id}")
        print("-" * 50)
