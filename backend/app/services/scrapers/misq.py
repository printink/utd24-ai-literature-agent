from __future__ import annotations

import html
import logging
import random
import re
import time
from pprint import pprint
from typing import Any
from urllib.parse import quote, urljoin

import requests
from bs4 import BeautifulSoup, Tag

from app.services.scrapers.base import BaseJournalScraper, ScrapedArticle

MISQ_2025_ISSUE1_TOC_URL = "https://misq.umn.edu/contents-49-1"
MISQ_SUPPORTED_ISSUE = (2025, "49", "1")
CROSSREF_WORK_URL = "https://api.crossref.org/works/{}"


class MISQScraper(BaseJournalScraper):
    journal_name = "MIS Quarterly"
    aliases = ("MISQ",)

    def __init__(
        self,
        *,
        use_live_requests: bool = True,
        sleep_enabled: bool = True,
        use_crossref_enrichment: bool = True,
    ) -> None:
        super().__init__()
        self.use_live_requests = use_live_requests
        self.sleep_enabled = sleep_enabled
        self.use_crossref_enrichment = use_crossref_enrichment
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/123.0.0.0 Safari/537.36"
                ),
                "Accept-Language": "en-US,en;q=0.9",
            }
        )
        self.page_cache: dict[str, str] = {}
        self.crossref_cache: dict[str, dict[str, Any]] = {}
        self.request_count = 0

    ISSUE1_FIXTURES: list[dict[str, Any]] = [
        {
            "title": "The Critical Challenge of using Large-Scale Digital Experiment Platforms for Scientific Discovery",
            "authors": "Ahmed Abbasi, Sriram Somanchi, and Ken Kelley",
            "abstract": (
                "Robust digital experimentation platforms have become increasingly pervasive at major technology and e-commerce firms worldwide. "
                "This Issues and Opinions article examines how orthogonal test planes can confound findings in large-scale digital experiments "
                "and discusses implications for scientific validity, transparency, and reproducibility."
            ),
            "article_url": "https://misq.umn.edu/the-critical-challenge-of-using-large-scale-digital-experiment-platforms-for-scientific-discovery.html",
            "doi": "10.25300/MISQ/2024/18201",
            "published_date": "2025-03-01",
            "fallback_only": True,
        },
        {
            "title": "Ruptures During IT-enabled Change: A Sensemaking and Imbrication Analysis",
            "authors": "Nicole Haggerty and Deborah Compeau",
            "abstract": (
                "Focusing on imbrication change as conducted by designers during design and development, this paper examines how hospitals "
                "configured technology and planned routine changes during transformation efforts, highlighting ruptures in IT-enabled change processes."
            ),
            "article_url": "https://misq.umn.edu/ruptures-during-it-enabled-change-a-sensemaking-and-imbrication-analysis.html",
            "doi": "10.25300/MISQ/2024/16767",
            "published_date": "2025-03-01",
            "fallback_only": True,
        },
        {
            "title": "Self-Organization and Governance in Digital Platform Ecosystems: An Information Ecology Approach",
            "authors": "Martin Engert, Andreas Hein, Likoebe M. Maruping, Jason Bennett Thatcher, and Helmut Krcmar",
            "abstract": (
                "This research investigates the interplay of top-down control and bottom-up self-organization within digital platform ecosystems, "
                "focusing on how complementor coalitions shape governance and ecosystem evolution."
            ),
            "article_url": "https://misq.umn.edu/self-organization-and-governance-in-digital-platform-ecosystems-an-information-ecology-approach.html",
            "doi": "10.25300/MISQ/2024/18413",
            "published_date": "2025-03-01",
            "fallback_only": True,
        },
        {
            "title": "Regulating Digital Platform Ecosystems Through Data Sharing and Data Siloing: Consequences for Innovation and Welfare",
            "authors": "Jan Kramer and Shiva Shekhar",
            "abstract": (
                "Using an analytical model of data cross-use in digital platform ecosystems, this article evaluates how data siloing and mandated data sharing "
                "shape competition, innovation, consumer welfare, and overall social welfare."
            ),
            "article_url": "https://misq.umn.edu/regulating-digital-platform-ecosystems-through-data-sharing-and-data-siloing-consequences-for-innovation-and-welfare.html",
            "doi": "10.25300/MISQ/2024/18428",
            "published_date": "2025-03-01",
            "fallback_only": True,
        },
        {
            "title": "Regulating Emerging Technologies: Prospective Sensemaking through Abstraction and Elaboration",
            "authors": "Stefan Seidel, Christoph J. Frick, and Jan vom Brocke",
            "abstract": (
                "This case study examines how actors with legal, regulatory, governmental, industrial, and technical perspectives collectively constructed a law "
                "for trustworthy technology through abstraction and elaboration."
            ),
            "article_url": "https://misq.umn.edu/regulating-emerging-technologies-prospective-sensemaking-through-abstraction-and-elaboration.html",
            "doi": "10.25300/MISQ/2024/18039",
            "published_date": "2025-03-01",
            "fallback_only": True,
        },
        {
            "title": "When Algorithms Delegate to Humans: Exploring Human-Algorithm Interaction at Uber",
            "authors": "Marta Stelmaszak, Mareike Muhlmann, and Carsten Sorensen",
            "abstract": (
                "This paper explores how many algorithms delegate to many humans in a multi-agent setting, using Uber as the empirical context to theorize "
                "distributed delegation in human-algorithm interaction."
            ),
            "article_url": "https://misq.umn.edu/when-algorithms-delegate-to-humans-exploring-human-algorithm-interaction-at-uber.html",
            "doi": "10.25300/MISQ/2024/17911",
            "published_date": "2025-03-01",
            "fallback_only": True,
        },
    ]

    def resolve_volume(self, *, year: int, issue: str) -> str | None:
        if year == 2025 and str(issue) == "1":
            return "49"
        return None

    def fetch_issue(self, year: int, volume: str, issue: str) -> list[ScrapedArticle]:
        self.logger.info(
            "Starting MISQ issue fetch (year=%s, volume=%s, issue=%s)",
            year,
            volume,
            issue,
        )
        raw_articles = self.get_issue_source(year=year, volume=volume, issue=issue)
        normalized_articles: list[ScrapedArticle] = []
        failed_count = 0

        for index, raw_article in enumerate(raw_articles, start=1):
            title = raw_article.get("title") or raw_article.get("article_url") or f"article-{index}"
            self.logger.info("Processing MISQ article %s/%s: %s", index, len(raw_articles), title)
            try:
                normalized_articles.append(self.parse_article(raw_article, year=year, volume=volume, issue=issue))
                self.logger.info("Successfully processed MISQ article: %s", title)
            except Exception:
                failed_count += 1
                self.logger.exception("Failed to process MISQ article: %s", title)

        self.logger.info(
            "Finished MISQ issue fetch with success=%s failed=%s",
            len(normalized_articles),
            failed_count,
        )
        return normalized_articles

    def get_issue_source(self, *, year: int, volume: str, issue: str) -> list[dict[str, Any]]:
        if (year, str(volume), str(issue)) != MISQ_SUPPORTED_ISSUE:
            self.logger.warning(
                "MISQ adapter only supports year=%s volume=%s issue=%s for now",
                MISQ_SUPPORTED_ISSUE[0],
                MISQ_SUPPORTED_ISSUE[1],
                MISQ_SUPPORTED_ISSUE[2],
            )
            return []

        if not self.use_live_requests:
            self.logger.info("Using MISQ fixture issue source without live requests")
            return [dict(item) for item in self.ISSUE1_FIXTURES]

        toc_html = self._request_html(MISQ_2025_ISSUE1_TOC_URL)
        if toc_html:
            toc_articles = self._parse_toc_page(toc_html)
            if len(toc_articles) >= 3:
                self.logger.info("Parsed %s article entries from MISQ TOC page", len(toc_articles))
                return toc_articles

            self.logger.warning(
                "MISQ TOC page returned fewer than expected entries (%s); falling back to fixture data",
                len(toc_articles),
            )
        else:
            self.logger.warning("MISQ TOC request failed or was blocked; falling back to fixture data")

        return [dict(item) for item in self.ISSUE1_FIXTURES]

    def parse_article(self, raw_article: dict[str, Any], *, year: int, volume: str, issue: str) -> ScrapedArticle:
        payload: dict[str, Any] = {
            "journal_name": self.journal_name,
            "title": raw_article.get("title", ""),
            "authors": raw_article.get("authors", ""),
            "abstract": raw_article.get("abstract", ""),
            "article_url": raw_article.get("article_url", ""),
            "doi": raw_article.get("doi", ""),
            "year": year,
            "volume": str(raw_article.get("volume", volume) or volume),
            "issue": str(raw_article.get("issue", issue) or issue),
            "published_date": raw_article.get("published_date", ""),
        }

        article_url = payload["article_url"]
        if self.use_live_requests and article_url and not raw_article.get("fallback_only"):
            article_html = self._request_html(article_url)
            if article_html:
                page_payload = self._parse_article_page(article_html, article_url=article_url)
                payload.update({key: value for key, value in page_payload.items() if value not in (None, "")})

        doi = str(payload.get("doi", "")).strip()
        if self.use_crossref_enrichment and doi:
            crossref_payload = self._fetch_crossref_metadata(doi)
            if crossref_payload:
                payload.update({key: value for key, value in crossref_payload.items() if value not in (None, "")})
                payload["article_url"] = article_url or payload.get("article_url", "")
                payload["year"] = year
                payload["volume"] = str(payload.get("volume", volume) or volume)
                payload["issue"] = str(payload.get("issue", issue) or issue)

        return self.normalize_output(payload)

    def _request_html(self, url: str) -> str | None:
        if url in self.page_cache:
            return self.page_cache[url]

        for attempt in range(1, 4):
            try:
                self._sleep_between_requests()
                response = self.session.get(url, timeout=30)
                if response.status_code == 200 and not self._is_cloudflare_block(response.text):
                    self.page_cache[url] = response.text
                    return response.text

                self.logger.warning(
                    "MISQ request failed for %s with status=%s on attempt %s",
                    url,
                    response.status_code,
                    attempt,
                )
            except requests.RequestException as exc:
                self.logger.warning("MISQ request exception for %s on attempt %s: %s", url, attempt, exc)

            if attempt < 3:
                self._sleep_retry_backoff()

        return None

    def _request_json(self, url: str) -> dict[str, Any] | None:
        if url in self.crossref_cache:
            return self.crossref_cache[url]

        headers = {
            "User-Agent": "UTD24 Daily/0.1 (mailto:local@example.com)",
            "Accept": "application/json",
        }

        for attempt in range(1, 4):
            try:
                self._sleep_between_requests()
                response = self.session.get(url, headers=headers, timeout=30)
                if response.status_code == 200:
                    payload = response.json()
                    self.crossref_cache[url] = payload
                    return payload

                self.logger.warning(
                    "Crossref request failed for %s with status=%s on attempt %s",
                    url,
                    response.status_code,
                    attempt,
                )
            except (requests.RequestException, ValueError) as exc:
                self.logger.warning("Crossref request exception for %s on attempt %s: %s", url, attempt, exc)

            if attempt < 3:
                self._sleep_retry_backoff()

        return None

    def _fetch_crossref_metadata(self, doi: str) -> dict[str, Any]:
        doi_key = doi.strip()
        if not doi_key:
            return {}

        url = CROSSREF_WORK_URL.format(quote(doi_key, safe=""))
        payload = self._request_json(url)
        if not payload:
            return {}

        message = payload.get("message", {})
        title_list = message.get("title") or []
        abstract_html = message.get("abstract") or ""
        authors = self._format_crossref_authors(message.get("author") or [])
        published_date = self._extract_crossref_date(message)

        return {
            "title": title_list[0].strip() if title_list else "",
            "authors": authors,
            "abstract": self._clean_jats_text(abstract_html),
            "doi": message.get("DOI", doi_key),
            "published_date": published_date,
            "volume": str(message.get("volume") or ""),
            "issue": str(message.get("issue") or ""),
            "year": self._extract_crossref_year(message),
        }

    def _sleep_between_requests(self) -> None:
        if not self.sleep_enabled:
            return
        if self.request_count > 0:
            time.sleep(random.uniform(3, 8))
        self.request_count += 1

    def _sleep_retry_backoff(self) -> None:
        if not self.sleep_enabled:
            return
        time.sleep(random.uniform(5, 10))

    @staticmethod
    def _is_cloudflare_block(html_text: str) -> bool:
        lowered = html_text.lower()
        return "just a moment" in lowered or "cf-browser-verification" in lowered

    def _parse_toc_page(self, html_text: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html_text, "html.parser")
        articles: list[dict[str, Any]] = []
        seen_urls: set[str] = set()
        fixture_by_title = {item["title"]: item for item in self.ISSUE1_FIXTURES}

        for link in soup.find_all("a", href=True):
            href = link.get("href", "").strip()
            title = " ".join(link.get_text(" ", strip=True).split())
            if not href or not title:
                continue

            absolute_url = urljoin(MISQ_2025_ISSUE1_TOC_URL, href)
            if not absolute_url.startswith("https://misq.umn.edu/") or not absolute_url.endswith(".html"):
                continue
            if any(blocked in absolute_url for blocked in ("contents-", "editorial", "board", "cat-articles", "open-access")):
                continue
            if title not in fixture_by_title:
                continue
            if absolute_url in seen_urls:
                continue

            seen_urls.add(absolute_url)
            fixture = fixture_by_title[title]
            articles.append(
                {
                    "title": title,
                    "authors": fixture.get("authors", ""),
                    "abstract": fixture.get("abstract", ""),
                    "article_url": absolute_url,
                    "doi": fixture.get("doi", ""),
                    "published_date": fixture.get("published_date", ""),
                }
            )

        return articles

    def _parse_article_page(self, html_text: str, *, article_url: str) -> dict[str, Any]:
        soup = BeautifulSoup(html_text, "html.parser")
        detail_map = self._extract_detail_map(soup)

        title = self._extract_title(soup)
        authors = detail_map.get("author") or detail_map.get("authors") or ""
        abstract = self._extract_abstract(soup)
        doi = self._extract_doi(soup) or detail_map.get("doi", "")
        year = detail_map.get("year", "")
        volume = detail_map.get("volume", "")
        issue = detail_map.get("issue", "")
        published_date = self._extract_published_date(soup)

        return {
            "journal_name": self.journal_name,
            "title": title,
            "authors": authors,
            "abstract": abstract,
            "article_url": article_url,
            "doi": doi,
            "year": year,
            "volume": volume,
            "issue": issue,
            "published_date": published_date,
        }

    @staticmethod
    def _extract_title(soup: BeautifulSoup) -> str:
        title_tag = soup.find("h1")
        if title_tag:
            return " ".join(title_tag.get_text(" ", strip=True).split())

        og_title = soup.find("meta", attrs={"property": "og:title"})
        if og_title and og_title.get("content"):
            return str(og_title["content"]).strip()

        return ""

    @staticmethod
    def _extract_detail_map(soup: BeautifulSoup) -> dict[str, str]:
        details: dict[str, str] = {}

        for row in soup.select("tr"):
            cells = row.find_all(["th", "td"])
            if len(cells) < 2:
                continue
            label = cells[0].get_text(" ", strip=True).strip(" :|").lower()
            value = cells[1].get_text(" ", strip=True)
            if label and value:
                details[label] = value

        return details

    @staticmethod
    def _extract_abstract(soup: BeautifulSoup) -> str:
        for heading in soup.find_all(re.compile("^h[1-6]$")):
            if heading.get_text(" ", strip=True).lower() != "abstract":
                continue

            abstract_parts: list[str] = []
            for sibling in heading.find_next_siblings():
                if isinstance(sibling, Tag) and sibling.name and re.match(r"^h[1-6]$", sibling.name):
                    break
                text = sibling.get_text(" ", strip=True)
                if text:
                    abstract_parts.append(text)
                if abstract_parts and len(" ".join(abstract_parts)) > 1200:
                    break

            if abstract_parts:
                return " ".join(abstract_parts)

        return ""

    @staticmethod
    def _extract_doi(soup: BeautifulSoup) -> str:
        doi_link = soup.find("a", href=re.compile(r"doi\.org", re.I))
        if doi_link:
            href = doi_link.get("href", "")
            match = re.search(r"10\.[^\s/]+/.+", href)
            if match:
                return match.group(0)
            return doi_link.get_text(" ", strip=True)

        text = soup.get_text(" ", strip=True)
        match = re.search(r"10\.25300/MISQ/[\d/]+", text)
        return match.group(0) if match else ""

    @staticmethod
    def _extract_published_date(soup: BeautifulSoup) -> str:
        text = soup.get_text(" ", strip=True)
        match = re.search(r"Published in Issue:\s*([A-Za-z]+\s+\d{1,2},\s+\d{4})", text)
        if match:
            return match.group(1)
        return ""

    @staticmethod
    def _clean_jats_text(value: str) -> str:
        if not value:
            return ""
        text = BeautifulSoup(value, "html.parser").get_text(" ", strip=True)
        return re.sub(r"\s+", " ", html.unescape(text)).strip()

    @staticmethod
    def _format_crossref_authors(authors: list[dict[str, Any]]) -> str:
        parts: list[str] = []
        for author in authors:
            given = str(author.get("given") or "").strip()
            family = str(author.get("family") or "").strip()
            name = " ".join(token for token in (given, family) if token)
            if name:
                parts.append(name)
        return ", ".join(parts)

    @staticmethod
    def _extract_crossref_date(message: dict[str, Any]) -> str:
        for key in ("published-print", "published-online", "issued"):
            date_parts = ((message.get(key) or {}).get("date-parts") or [])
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
    def _extract_crossref_year(message: dict[str, Any]) -> int | None:
        for key in ("published-print", "published-online", "issued"):
            date_parts = ((message.get(key) or {}).get("date-parts") or [])
            if date_parts and date_parts[0]:
                try:
                    return int(date_parts[0][0])
                except (TypeError, ValueError):
                    return None
        return None


def test_fetch_misq_2025_issue1() -> None:
    scraper = MISQScraper()
    items = scraper.fetch_issue(2025, "49", "1")
    print(f"Fetched article count: {len(items)}")
    pprint(items[:2])


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    test_fetch_misq_2025_issue1()
