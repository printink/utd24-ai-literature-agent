from app.services.crossref_service import CrossrefService
from app.services.openalex_service import OpenAlexService
from app.services.scrapers import registry


class StubCrossrefService(CrossrefService):
    def __init__(self, payloads):
        super().__init__()
        self.payloads = payloads

    def _request_json(self, url: str, *, params: dict[str, object]):
        return self.payloads.pop(0) if self.payloads else None


class StubOpenAlexService(OpenAlexService):
    def __init__(self, source_payload=None, works_payload=None, doi_payload=None):
        super().__init__()
        self.source_payload = source_payload
        self.works_payload = works_payload
        self.doi_payload = doi_payload

    def lookup_source(self, journal_name: str):
        return self.source_payload

    def fetch_journal_issue(self, *, journal_name: str, year: int, volume: str | None, issue: str | None, source_id: str | None):
        return self.works_payload or []

    def fetch_work_by_doi(self, doi: str, *, journal_name: str):
        return self.doi_payload


def test_crossref_service_filters_and_normalizes_issue_results():
    service = StubCrossrefService(
        [
            {
                "message": {
                    "items": [
                        {
                            "title": ["Matching Paper"],
                            "author": [{"given": "Ada", "family": "Lovelace"}],
                            "abstract": "<jats:p>Structured abstract text.</jats:p>",
                            "DOI": "10.1000/test.1",
                            "volume": "49",
                            "issue": "1",
                            "resource": {"primary": {"URL": "https://example.org/paper-1"}},
                            "published-print": {"date-parts": [[2025, 3, 1]]},
                        },
                        {
                            "title": ["Wrong Issue"],
                            "DOI": "10.1000/test.2",
                            "volume": "49",
                            "issue": "2",
                            "published-print": {"date-parts": [[2025, 3, 1]]},
                        },
                    ]
                }
            }
        ]
    )

    items = service.fetch_journal_issue(
        journal_name="MIS Quarterly",
        issns=["0276-7783"],
        year=2025,
        volume="49",
        issue="1",
    )

    assert len(items) == 1
    assert items[0]["title"] == "Matching Paper"
    assert items[0]["authors"] == "Ada Lovelace"
    assert items[0]["abstract"] == "Structured abstract text."
    assert items[0]["article_url"] == "https://example.org/paper-1"
    assert items[0]["keywords"] == []
    assert items[0]["_primary_source"] == "Crossref"


def test_openalex_service_reconstructs_abstract_and_normalizes():
    service = OpenAlexService()
    payload = {
        "id": "https://openalex.org/W1",
        "display_name": "OpenAlex Paper",
        "authorships": [{"author": {"display_name": "Grace Hopper"}}],
        "abstract_inverted_index": {"OpenAlex": [0], "abstract": [1]},
        "primary_location": {"landing_page_url": "https://example.org/openalex-paper"},
        "doi": "https://doi.org/10.1000/openalex.1",
        "publication_year": 2025,
        "publication_date": "2025-03-01",
        "biblio": {"volume": "49", "issue": "1"},
        "keywords": [{"display_name": "Information Systems"}],
    }

    item = service._normalize_work(payload, journal_name="MIS Quarterly", source_label="OpenAlex:issue")

    assert item["title"] == "OpenAlex Paper"
    assert item["authors"] == "Grace Hopper"
    assert item["abstract"] == "OpenAlex abstract"
    assert item["doi"] == "10.1000/openalex.1"
    assert item["keywords"] == []
    assert item["_primary_source"] == "OpenAlex"


def test_fetch_journal_issue_prefers_api_and_uses_openalex_for_enrichment(monkeypatch):
    class FakeCrossrefService:
        def fetch_journal_issue(self, *, journal_name: str, issns: list[str], year: int, volume: str | None, issue: str | None):
            return [
                {
                    "journal_name": journal_name,
                    "title": "API First Paper",
                    "authors": "",
                    "abstract": "",
                    "article_url": "https://doi.org/10.1000/api.1",
                    "doi": "10.1000/api.1",
                    "keywords": [],
                    "year": year,
                    "volume": volume or "49",
                    "issue": issue or "1",
                    "published_date": "2025-03-01",
                    "_source_trace": ["Crossref:0276-7783"],
                    "_primary_source": "Crossref",
                }
            ]

        def fetch_work_by_doi(self, doi: str, *, journal_name: str):
            return None

        def fetch_work_by_title(self, title: str, *, journal_name: str, year: int | None = None, issns: list[str] | None = None):
            return None

    class FakeOpenAlexService:
        def lookup_source(self, journal_name: str):
            return {"id": "https://openalex.org/S1", "issn_l": "0276-7783", "issns": ["0276-7783"]}

        def fetch_journal_issue(self, *, journal_name: str, year: int, volume: str | None, issue: str | None, source_id: str | None):
            return []

        def fetch_work_by_doi(self, doi: str, *, journal_name: str):
            return {
                "journal_name": journal_name,
                "title": "API First Paper",
                "authors": "Grace Hopper",
                "abstract": "Filled by OpenAlex enrichment.",
                "article_url": "https://example.org/api-first-paper",
                "doi": doi,
                "keywords": ["Information Systems", "Metadata Enrichment"],
                "year": 2025,
                "volume": "49",
                "issue": "1",
                "published_date": "2025-03-01",
                "_source_trace": ["OpenAlex:doi"],
                "_primary_source": "OpenAlex",
            }

        def fetch_work_by_title(self, title: str, *, journal_name: str, year: int | None = None, source_id: str | None = None):
            return None

    monkeypatch.setattr(registry, "CrossrefService", FakeCrossrefService)
    monkeypatch.setattr(registry, "OpenAlexService", FakeOpenAlexService)
    monkeypatch.setattr(registry, "_fetch_scraper_articles", lambda **kwargs: (_ for _ in ()).throw(AssertionError("scraper should not run")))

    items = registry.fetch_journal_issue("MIS Quarterly", 2025, "49", "1", use_scraper_fallback=False)

    assert len(items) == 1
    assert items[0]["title"] == "API First Paper"
    assert items[0]["authors"] == "Grace Hopper"
    assert items[0]["abstract"] == "Filled by OpenAlex enrichment."
    assert items[0]["article_url"] == "https://example.org/api-first-paper"
    assert "Information Systems" in items[0]["keywords"]


def test_fetch_journal_issue_uses_title_search_when_doi_is_missing(monkeypatch):
    class FakeCrossrefService:
        def fetch_journal_issue(self, *, journal_name: str, issns: list[str], year: int, volume: str | None, issue: str | None):
            return [
                {
                    "journal_name": journal_name,
                    "title": "Title Search Paper",
                    "authors": "",
                    "abstract": "",
                    "article_url": "https://example.org/title-search-paper",
                    "doi": "",
                    "keywords": [],
                    "year": year,
                    "volume": volume or "12",
                    "issue": issue or "3",
                    "published_date": "2025-06-01",
                    "_source_trace": ["Crossref:1111-1111"],
                    "_primary_source": "Crossref",
                }
            ]

        def fetch_work_by_doi(self, doi: str, *, journal_name: str):
            return None

        def fetch_work_by_title(self, title: str, *, journal_name: str, year: int | None = None, issns: list[str] | None = None):
            return {
                "journal_name": journal_name,
                "title": "Title Search Paper",
                "authors": "Ada Lovelace",
                "abstract": "Recovered from Crossref title search.",
                "article_url": "https://example.org/title-search-paper",
                "doi": "10.1000/title.1",
                "keywords": ["Archival Study"],
                "year": year,
                "volume": "12",
                "issue": "3",
                "published_date": "2025-06-01",
                "_source_trace": ["Crossref:title"],
                "_primary_source": "Crossref",
            }

    class FakeOpenAlexService:
        def lookup_source(self, journal_name: str):
            return {"id": "https://openalex.org/S2", "issn_l": "1111-1111", "issns": ["1111-1111"]}

        def fetch_journal_issue(self, *, journal_name: str, year: int, volume: str | None, issue: str | None, source_id: str | None):
            return []

        def fetch_work_by_doi(self, doi: str, *, journal_name: str):
            return None

        def fetch_work_by_title(self, title: str, *, journal_name: str, year: int | None = None, source_id: str | None = None):
            return None

    monkeypatch.setattr(registry, "CrossrefService", FakeCrossrefService)
    monkeypatch.setattr(registry, "OpenAlexService", FakeOpenAlexService)
    monkeypatch.setattr(registry, "_fetch_scraper_articles", lambda **kwargs: [])

    items = registry.fetch_journal_issue("Management Science", 2025, "12", "3", use_scraper_fallback=False)

    assert len(items) == 1
    assert items[0]["doi"] == "10.1000/title.1"
    assert items[0]["authors"] == "Ada Lovelace"
    assert items[0]["abstract"] == "Recovered from Crossref title search."
    assert items[0]["keywords"] == ["Archival Study"]


def test_fetch_journal_issue_uses_scraper_only_when_api_is_incomplete(monkeypatch):
    class FakeCrossrefService:
        def fetch_journal_issue(self, *, journal_name: str, issns: list[str], year: int, volume: str | None, issue: str | None):
            return []

        def fetch_work_by_doi(self, doi: str, *, journal_name: str):
            return None

        def fetch_work_by_title(self, title: str, *, journal_name: str, year: int | None = None, issns: list[str] | None = None):
            return None

    class FakeOpenAlexService:
        def lookup_source(self, journal_name: str):
            return {"id": "https://openalex.org/S1", "issn_l": "0276-7783", "issns": ["0276-7783"]}

        def fetch_journal_issue(self, *, journal_name: str, year: int, volume: str | None, issue: str | None, source_id: str | None):
            return []

        def fetch_work_by_doi(self, doi: str, *, journal_name: str):
            return None

        def fetch_work_by_title(self, title: str, *, journal_name: str, year: int | None = None, source_id: str | None = None):
            return None

    monkeypatch.setattr(registry, "CrossrefService", FakeCrossrefService)
    monkeypatch.setattr(registry, "OpenAlexService", FakeOpenAlexService)
    monkeypatch.setattr(
        registry,
        "_fetch_scraper_articles",
        lambda **kwargs: [
            {
                "journal_name": "MIS Quarterly",
                "title": "Fallback Scraper Paper",
                "authors": "Scraper Author",
                "abstract": "Scraper abstract.",
                "article_url": "https://example.org/fallback-scraper-paper",
                "doi": "10.1000/fallback.1",
                "keywords": ["Fallback Metadata"],
                "year": 2025,
                "volume": "49",
                "issue": "1",
                "published_date": "2025-03-01",
                "_source_trace": ["Scraper:MISQScraper"],
                "_primary_source": "Scraper",
            }
        ],
    )

    items = registry.fetch_journal_issue("MIS Quarterly", 2025, "49", "1", use_scraper_fallback=True)

    assert len(items) == 1
    assert items[0]["title"] == "Fallback Scraper Paper"
    assert items[0]["authors"] == "Scraper Author"
    assert items[0]["keywords"] == ["Fallback Metadata"]
