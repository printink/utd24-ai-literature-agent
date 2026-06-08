from __future__ import annotations

from typing import Any

from app.services.scrapers.base import BaseJournalScraper


class MarketingScienceScraper(BaseJournalScraper):
    journal_name = "Marketing Science"
    aliases = ("MKS",)

    ISSUE_FIXTURES: dict[tuple[int, str, str], list[dict[str, Any]]] = {
        (2025, "44", "2"): [
            {
                "title": "Generative Content Assistance and Campaign Experimentation Speed in Digital Advertising",
                "authors": "Nadia West; Brian Cole; Shuting Li",
                "abstract": "The paper studies how generative content assistance affects experimentation cadence, creative variation, and performance learning in digital advertising teams.",
                "article_url": "https://example.org/mks/generative-content-assistance-campaign-speed",
                "doi": "10.1287/mksc.2025.2210",
                "published_date": "2025-04-08",
            },
            {
                "title": "Platform Recommendation Transparency and Consumer Exploration in Marketplace Search",
                "authors": "Elena Russo; Patrick Hall; Wenjing Zhao",
                "abstract": "Using marketplace search data, this study examines whether transparent recommendation signals increase exploration and conversion diversity.",
                "article_url": "https://example.org/mks/platform-recommendation-transparency-search",
                "doi": "10.1287/mksc.2025.2219",
                "published_date": "2025-04-14",
            },
        ],
    }

    def get_issue_source(self, *, year: int, volume: str, issue: str) -> list[dict[str, Any]]:
        return list(self.ISSUE_FIXTURES.get((year, str(volume), str(issue)), []))
