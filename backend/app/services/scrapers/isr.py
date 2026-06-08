from __future__ import annotations

from typing import Any

from app.services.scrapers.base import BaseJournalScraper


class ISRScraper(BaseJournalScraper):
    journal_name = "Information Systems Research"
    aliases = ("ISR",)

    ISSUE_FIXTURES: dict[tuple[int, str, str], list[dict[str, Any]]] = {
        (2025, "36", "2"): [
            {
                "title": "Human-AI Collaboration in Online Service Recovery: Evidence from Conversational Support Logs",
                "authors": "Priya Natarajan; Ethan Brooks; Minseo Park",
                "abstract": "Using millions of customer support interactions, this paper studies when human agents should intervene in AI-mediated service recovery.",
                "article_url": "https://example.org/isr/human-ai-collaboration-service-recovery",
                "doi": "10.1287/isre.2025.1278",
                "published_date": "2025-03-05",
            },
            {
                "title": "Digital Trace Signals for Early Detection of Team Coordination Breakdowns",
                "authors": "Andrea Silva; Kevin Moore; Rui Zhang",
                "abstract": "This research develops a predictive framework for identifying coordination breakdowns in distributed teams using digital trace data.",
                "article_url": "https://example.org/isr/digital-trace-signals-team-coordination",
                "doi": "10.1287/isre.2025.1291",
                "published_date": "2025-03-18",
            },
        ],
    }

    def get_issue_source(self, *, year: int, volume: str, issue: str) -> list[dict[str, Any]]:
        return list(self.ISSUE_FIXTURES.get((year, str(volume), str(issue)), []))
