from __future__ import annotations

import html
import logging
import re
from typing import Any
from urllib.parse import quote

import requests

CROSSREF_BASE_URL = "https://api.crossref.org"
FRONT_MATTER_TITLES = {
    "editorial board",
    "focus on authors",
    "from the editor",
    "table of contents",
    "masthead",
}


class CrossrefService:
    def __init__(self, session: requests.Session | None = None) -> None:
        self.logger = logging.getLogger("app.metadata.crossref")
        self.session = session or requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "UTD24 Daily/0.1 (mailto:local@example.com)",
                "Accept": "application/json",
            }
        )

    def fetch_journal_issue(
        self,
        *,
        journal_name: str,
        issns: list[str],
        year: int,
        volume: str | None,
        issue: str | None,
    ) -> list[dict[str, Any]]:
        return [
            item
            for item in self.fetch_journal_year(
                journal_name=journal_name,
                issns=issns,
                year=year,
            )
            if self._matches_issue(item, year=year, volume=volume, issue=issue)
        ]

    def fetch_journal_year(
        self,
        *,
        journal_name: str,
        issns: list[str],
        year: int,
    ) -> list[dict[str, Any]]:
        articles: list[dict[str, Any]] = []
        seen_keys: set[str] = set()

        for issn in issns:
            payload = self._request_json(
                f"{CROSSREF_BASE_URL}/journals/{issn}/works",
                params={
                    "filter": f"from-pub-date:{year}-01-01,until-pub-date:{year}-12-31",
                    "rows": 200,
                    "sort": "published",
                    "order": "asc",
                    "mailto": "local@example.com",
                },
            )
            items = ((payload or {}).get("message") or {}).get("items") or []
            self.logger.info("Crossref returned %s raw items for %s via ISSN %s", len(items), journal_name, issn)

            for item in items:
                normalized = self._normalize_work(item, journal_name=journal_name, source_label=f"Crossref:{issn}")
                if not self._is_article_like(item, normalized):
                    continue
                if normalized.get("year") and int(normalized["year"]) != int(year):
                    return_year = int(normalized["year"])
                    if return_year != int(year):
                        continue
                article_key = self._article_key(normalized)
                if not article_key or article_key in seen_keys:
                    continue
                seen_keys.add(article_key)
                articles.append(normalized)

        self.logger.info("Crossref normalized %s year-matched articles for %s", len(articles), journal_name)
        return articles

    def fetch_work_by_doi(self, doi: str, *, journal_name: str) -> dict[str, Any] | None:
        normalized_doi = self._normalize_doi(doi)
        if not normalized_doi:
            return None

        payload = self._request_json(
            f"{CROSSREF_BASE_URL}/works/{quote(normalized_doi, safe='')}",
            params={"mailto": "local@example.com"},
        )
        message = (payload or {}).get("message")
        if not message:
            return None
        normalized = self._normalize_work(message, journal_name=journal_name, source_label="Crossref:doi")
        return normalized if self._is_article_like(message, normalized) else None

    def fetch_work_by_title(
        self,
        title: str,
        *,
        journal_name: str,
        year: int | None = None,
        issns: list[str] | None = None,
    ) -> dict[str, Any] | None:
        cleaned_title = str(title).strip()
        if not cleaned_title:
            return None

        search_targets = issns or [None]
        candidates: list[dict[str, Any]] = []
        for issn in search_targets:
            base_url = f"{CROSSREF_BASE_URL}/journals/{issn}/works" if issn else f"{CROSSREF_BASE_URL}/works"
            payload = self._request_json(
                base_url,
                params={
                    "query.title": cleaned_title,
                    "rows": 10,
                    "mailto": "local@example.com",
                },
            )
            items = ((payload or {}).get("message") or {}).get("items") or []
            for item in items:
                normalized = self._normalize_work(item, journal_name=journal_name, source_label="Crossref:title")
                if not self._is_article_like(item, normalized):
                    continue
                if year is not None and normalized.get("year") not in (None, year):
                    continue
                candidates.append(normalized)
            if candidates:
                break

        return self._pick_best_title_match(candidates, cleaned_title)

    def _request_json(self, url: str, *, params: dict[str, Any]) -> dict[str, Any] | None:
        try:
            response = self.session.get(url, params=params, timeout=30)
            if response.status_code != 200:
                self.logger.warning("Crossref request failed url=%s status=%s", response.url, response.status_code)
                return None
            return response.json()
        except (requests.RequestException, ValueError) as exc:
            self.logger.warning("Crossref request exception url=%s error=%s", url, exc)
            return None

    def _normalize_work(self, payload: dict[str, Any], *, journal_name: str, source_label: str) -> dict[str, Any]:
        doi = self._normalize_doi(payload.get("DOI") or payload.get("doi") or "")
        article_url = self._extract_article_url(payload, doi)
        published_date = self._extract_published_date(payload)
        year = self._extract_year(payload)
        title_list = payload.get("title") or []
        return {
            "journal_name": journal_name,
            "title": (title_list[0] if title_list else payload.get("title") or "").strip(),
            "authors": self._format_authors(payload.get("author") or []),
            "abstract": self._clean_jats_text(payload.get("abstract") or ""),
            "article_url": article_url,
            "doi": doi,
            "year": year,
            "volume": str(payload.get("volume") or "").strip(),
            "issue": str(payload.get("issue") or "").strip(),
            "published_date": published_date,
            # Crossref subject terms are journal/category labels rather than paper keywords,
            # so we keep keywords empty here and only store source-provided article keywords elsewhere.
            "keywords": [],
            "_source_trace": [source_label],
            "_primary_source": "Crossref",
        }

    @classmethod
    def _is_article_like(cls, raw_payload: dict[str, Any], normalized_payload: dict[str, Any]) -> bool:
        work_type = str(raw_payload.get("type") or "").strip().lower()
        if work_type in {"journal-issue", "journal-volume", "other"}:
            return False
        title = str(normalized_payload.get("title") or "").strip()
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
    def _article_key(payload: dict[str, Any]) -> str:
        doi = str(payload.get("doi") or "").strip().lower()
        if doi:
            return f"doi:{doi}"
        article_url = str(payload.get("article_url") or "").strip().lower()
        if article_url:
            return f"url:{article_url}"
        title = str(payload.get("title") or "").strip().lower()
        year = str(payload.get("year") or "")
        return f"title:{title}|year:{year}" if title else ""

    @staticmethod
    def _matches_issue(payload: dict[str, Any], *, year: int, volume: str | None, issue: str | None) -> bool:
        if payload.get("year") and int(payload["year"]) != int(year):
            return False
        if volume and str(payload.get("volume", "")).strip() != str(volume).strip():
            return False
        if issue and str(payload.get("issue", "")).strip() != str(issue).strip():
            return False
        return True

    @staticmethod
    def _normalize_doi(value: str) -> str:
        cleaned = str(value).strip()
        cleaned = re.sub(r"^https?://(dx\.)?doi\.org/", "", cleaned, flags=re.I)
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

    @staticmethod
    def _format_authors(authors: list[dict[str, Any]]) -> str:
        parts: list[str] = []
        for author in authors:
            given = str(author.get("given") or "").strip()
            family = str(author.get("family") or "").strip()
            name = " ".join(token for token in (given, family) if token)
            if name:
                parts.append(name)
        return ", ".join(parts)

    @staticmethod
    def _extract_article_url(payload: dict[str, Any], doi: str) -> str:
        resource_primary = ((payload.get("resource") or {}).get("primary") or {}).get("URL")
        if resource_primary:
            return str(resource_primary).strip()

        for link in payload.get("link") or []:
            url = str(link.get("URL") or "").strip()
            if url:
                return url

        if doi:
            return f"https://doi.org/{doi}"
        return ""

    @staticmethod
    def _extract_published_date(payload: dict[str, Any]) -> str:
        for key in ("published-print", "published-online", "issued"):
            date_parts = ((payload.get(key) or {}).get("date-parts") or [])
            if not date_parts:
                continue
            first = date_parts[0]
            if len(first) >= 3:
                return f"{first[0]:04d}-{first[1]:02d}-{first[2]:02d}"
            if len(first) >= 2:
                return f"{first[0]:04d}-{first[1]:02d}-01"
            if len(first) == 1:
                return f"{first[0]:04d}-01-01"
        return ""

    @staticmethod
    def _extract_year(payload: dict[str, Any]) -> int | None:
        for key in ("published-print", "published-online", "issued"):
            date_parts = ((payload.get(key) or {}).get("date-parts") or [])
            if date_parts and date_parts[0]:
                try:
                    return int(date_parts[0][0])
                except (TypeError, ValueError):
                    return None
        return None

    @staticmethod
    def _clean_jats_text(value: str) -> str:
        if not value:
            return ""
        text = re.sub(r"<[^>]+>", " ", str(value))
        return re.sub(r"\s+", " ", html.unescape(text)).strip()
