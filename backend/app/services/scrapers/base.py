from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any, TypedDict


FRONT_MATTER_TITLES = {
    "editorial board",
    "focus on authors",
    "from the editor",
    "table of contents",
    "masthead",
}


class ScrapedArticle(TypedDict, total=False):
    journal_name: str
    title: str
    authors: str
    abstract: str
    article_url: str
    doi: str
    keywords: list[str] | str
    year: int | None
    volume: str
    issue: str
    published_date: str


class UnsupportedIssueError(Exception):
    pass


class BaseJournalScraper(ABC):
    journal_name: str
    aliases: tuple[str, ...] = ()

    def __init__(self) -> None:
        self.logger = logging.getLogger(f"app.scrapers.{self.__class__.__name__}")

    def resolve_volume(self, *, year: int, issue: str) -> str | None:
        return None

    def fetch_issue(self, year: int, volume: str, issue: str) -> list[ScrapedArticle]:
        self.logger.info(
            "Fetching issue for %s (year=%s, volume=%s, issue=%s)",
            self.journal_name,
            year,
            volume,
            issue,
        )
        raw_articles = self.get_issue_source(year=year, volume=volume, issue=issue)
        normalized_articles: list[ScrapedArticle] = []

        for index, raw_article in enumerate(raw_articles, start=1):
            try:
                normalized_articles.append(
                    self.parse_article(raw_article, year=year, volume=volume, issue=issue)
                )
            except Exception:
                self.logger.exception(
                    "Failed to parse article #%s for %s (year=%s, volume=%s, issue=%s)",
                    index,
                    self.journal_name,
                    year,
                    volume,
                    issue,
                )

        self.logger.info(
            "Finished issue fetch for %s with %s normalized articles",
            self.journal_name,
            len(normalized_articles),
        )
        return normalized_articles

    @abstractmethod
    def get_issue_source(self, *, year: int, volume: str, issue: str) -> list[dict[str, Any]]:
        """Return adapter-specific raw article payloads for an issue."""

    def parse_article(self, raw_article: dict[str, Any], *, year: int, volume: str, issue: str) -> ScrapedArticle:
        payload = {
            "journal_name": raw_article.get("journal_name", self.journal_name),
            "title": raw_article.get("title", ""),
            "authors": raw_article.get("authors", ""),
            "abstract": raw_article.get("abstract", ""),
            "article_url": raw_article.get("article_url", ""),
            "doi": raw_article.get("doi", ""),
            "keywords": raw_article.get("keywords", []),
            "year": raw_article.get("year", year),
            "volume": str(raw_article.get("volume", volume) or ""),
            "issue": str(raw_article.get("issue", issue) or ""),
            "published_date": raw_article.get("published_date", ""),
        }
        return self.normalize_output(payload)

    def normalize_output(self, payload: dict[str, Any]) -> ScrapedArticle:
        title = str(payload.get("title", "")).strip()
        if not title:
            raise ValueError("Missing article title during normalization")
        if title.casefold() in FRONT_MATTER_TITLES:
            raise ValueError("Front matter entry filtered during normalization")

        year_value = payload.get("year")
        normalized_year = int(year_value) if year_value not in (None, "") else None

        return ScrapedArticle(
            journal_name=str(payload.get("journal_name", self.journal_name)).strip(),
            title=title,
            authors=str(payload.get("authors", "")).strip(),
            abstract=str(payload.get("abstract", "")).strip(),
            article_url=str(payload.get("article_url", "")).strip(),
            doi=str(payload.get("doi", "")).strip(),
            keywords=payload.get("keywords", []),
            year=normalized_year,
            volume=str(payload.get("volume", "")).strip(),
            issue=str(payload.get("issue", "")).strip(),
            published_date=str(payload.get("published_date", "")).strip(),
        )
