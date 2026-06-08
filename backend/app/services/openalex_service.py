from __future__ import annotations

import logging
import re
from typing import Any

import requests

OPENALEX_BASE_URL = "https://api.openalex.org"
FRONT_MATTER_TITLES = {
    "editorial board",
    "focus on authors",
    "from the editor",
    "table of contents",
    "masthead",
}


class OpenAlexService:
    def __init__(self, session: requests.Session | None = None) -> None:
        self.logger = logging.getLogger("app.metadata.openalex")
        self.session = session or requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "UTD24 Daily/0.1 (mailto:local@example.com)",
                "Accept": "application/json",
            }
        )

    def lookup_source(self, journal_name: str) -> dict[str, Any] | None:
        payload = self._request_json(
            f"{OPENALEX_BASE_URL}/sources",
            params={
                "search": journal_name,
                "per-page": 10,
                "mailto": "local@example.com",
            },
        )
        results = (payload or {}).get("results") or []
        if not results:
            self.logger.warning("OpenAlex source lookup returned no results for %s", journal_name)
            return None

        journal_name_lower = journal_name.casefold()
        exact_match = next(
            (item for item in results if str(item.get("display_name") or "").casefold() == journal_name_lower),
            None,
        )
        selected = exact_match or results[0]
        self.logger.info(
            "OpenAlex resolved %s to source=%s issn_l=%s",
            journal_name,
            selected.get("id"),
            selected.get("issn_l"),
        )
        return {
            "id": selected.get("id"),
            "display_name": selected.get("display_name"),
            "issn_l": selected.get("issn_l"),
            "issns": [str(item).strip() for item in selected.get("issn") or [] if str(item).strip()],
            "counts_by_year": selected.get("counts_by_year") or [],
        }

    def fetch_journal_issue(
        self,
        *,
        journal_name: str,
        year: int,
        volume: str | None,
        issue: str | None,
        source_id: str | None,
    ) -> list[dict[str, Any]]:
        return [
            item
            for item in self.fetch_journal_year(
                journal_name=journal_name,
                year=year,
                source_id=source_id,
            )
            if self._matches_issue(item, volume=volume, issue=issue)
        ]

    def fetch_journal_year(
        self,
        *,
        journal_name: str,
        year: int,
        source_id: str | None,
    ) -> list[dict[str, Any]]:
        filters = [f"publication_year:{year}"]
        if source_id:
            filters.append(f"primary_location.source.id:{source_id}")

        payload = self._request_json(
            f"{OPENALEX_BASE_URL}/works",
            params={
                "filter": ",".join(filters),
                "per-page": 200,
                "sort": "publication_date:asc",
                "mailto": "local@example.com",
            },
        )
        results = (payload or {}).get("results") or []
        self.logger.info("OpenAlex returned %s raw works for %s", len(results), journal_name)
        normalized_items = [self._normalize_work(item, journal_name=journal_name, source_label="OpenAlex:issue") for item in results]
        return [item for item in normalized_items if self._is_article_like(item)]

    def fetch_work_by_doi(self, doi: str, *, journal_name: str) -> dict[str, Any] | None:
        normalized_doi = self._normalize_doi(doi)
        if not normalized_doi:
            return None

        payload = self._request_json(
            f"{OPENALEX_BASE_URL}/works",
            params={
                "filter": f"doi:https://doi.org/{normalized_doi}",
                "per-page": 1,
                "mailto": "local@example.com",
            },
        )
        results = (payload or {}).get("results") or []
        if not results:
            return None
        item = self._normalize_work(results[0], journal_name=journal_name, source_label="OpenAlex:doi")
        return item if self._is_article_like(item) else None

    def fetch_work_by_title(
        self,
        title: str,
        *,
        journal_name: str,
        year: int | None = None,
        source_id: str | None = None,
    ) -> dict[str, Any] | None:
        cleaned_title = str(title).strip()
        if not cleaned_title:
            return None

        filters: list[str] = []
        if year is not None:
            filters.append(f"publication_year:{year}")
        if source_id:
            filters.append(f"primary_location.source.id:{source_id}")

        payload = self._request_json(
            f"{OPENALEX_BASE_URL}/works",
            params={
                "search": cleaned_title,
                "filter": ",".join(filters) if filters else None,
                "per-page": 10,
                "mailto": "local@example.com",
            },
        )
        results = (payload or {}).get("results") or []
        candidates = [
            self._normalize_work(item, journal_name=journal_name, source_label="OpenAlex:title")
            for item in results
        ]
        candidates = [item for item in candidates if self._is_article_like(item)]
        return self._pick_best_title_match(candidates, cleaned_title)

    def _request_json(self, url: str, *, params: dict[str, Any]) -> dict[str, Any] | None:
        sanitized_params = {key: value for key, value in params.items() if value not in (None, "")}
        try:
            response = self.session.get(url, params=sanitized_params, timeout=30)
            if response.status_code != 200:
                self.logger.warning("OpenAlex request failed url=%s status=%s", response.url, response.status_code)
                return None
            return response.json()
        except (requests.RequestException, ValueError) as exc:
            self.logger.warning("OpenAlex request exception url=%s error=%s", url, exc)
            return None

    def _normalize_work(self, payload: dict[str, Any], *, journal_name: str, source_label: str) -> dict[str, Any]:
        doi = self._normalize_doi(
            payload.get("doi")
            or ((payload.get("ids") or {}).get("doi") or "")
        )
        primary_location = payload.get("primary_location") or {}
        biblio = payload.get("biblio") or {}

        return {
            "journal_name": journal_name,
            "title": str(payload.get("display_name") or "").strip(),
            "authors": ", ".join(
                str(((authorship.get("author") or {}).get("display_name")) or "").strip()
                for authorship in payload.get("authorships") or []
                if str(((authorship.get("author") or {}).get("display_name")) or "").strip()
            ),
            "abstract": self._reconstruct_abstract(payload.get("abstract_inverted_index") or {}),
            "article_url": str(primary_location.get("landing_page_url") or (f"https://doi.org/{doi}" if doi else "")).strip(),
            "doi": doi,
            "year": payload.get("publication_year"),
            "volume": str(biblio.get("volume") or "").strip(),
            "issue": str(biblio.get("issue") or "").strip(),
            "published_date": str(payload.get("publication_date") or "").strip(),
            "keywords": [],
            "_source_trace": [source_label],
            "_primary_source": "OpenAlex",
        }

    @classmethod
    def _is_article_like(cls, payload: dict[str, Any]) -> bool:
        title = str(payload.get("title") or "").strip()
        if not title:
            return False
        if cls._looks_like_front_matter(title):
            return False
        return True

    @staticmethod
    def _looks_like_front_matter(title: str) -> bool:
        normalized = str(title).strip().casefold()
        return normalized in FRONT_MATTER_TITLES

    @staticmethod
    def _matches_issue(payload: dict[str, Any], *, volume: str | None, issue: str | None) -> bool:
        if volume and str(payload.get("volume") or "").strip() != str(volume).strip():
            return False
        if issue and str(payload.get("issue") or "").strip() != str(issue).strip():
            return False
        return True

    @staticmethod
    def _reconstruct_abstract(abstract_index: dict[str, list[int]]) -> str:
        if not abstract_index:
            return ""
        positions: dict[int, str] = {}
        for word, indexes in abstract_index.items():
            for index in indexes:
                positions[int(index)] = word
        return " ".join(word for _, word in sorted(positions.items())).strip()

    @staticmethod
    def _normalize_doi(value: str) -> str:
        cleaned = str(value).strip()
        cleaned = re.sub(r"^https?://doi\.org/", "", cleaned, flags=re.I)
        return cleaned.strip()

    @staticmethod
    def _normalize_title(value: str) -> str:
        return re.sub(r"\W+", "", str(value).casefold())

    @classmethod
    def _pick_best_title_match(cls, candidates: list[dict[str, Any]], title: str) -> dict[str, Any] | None:
        if not candidates:
            return None
        target = cls._normalize_title(title)
        exact_match = next((item for item in candidates if cls._normalize_title(item.get("title") or "") == target), None)
        if exact_match:
            return exact_match
        contains_match = next(
            (
                item
                for item in candidates
                if target and target in cls._normalize_title(item.get("title") or "")
            ),
            None,
        )
        return contains_match or candidates[0]
