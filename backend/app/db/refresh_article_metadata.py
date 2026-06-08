from __future__ import annotations

from app.db.session import SessionLocal
from app.services.article_metadata_refresh_service import refresh_all_article_metadata


def main() -> None:
    with SessionLocal() as session:
        summary = refresh_all_article_metadata(session)
    print(
        "Article metadata refresh completed: "
        f"total={summary['total']} updated={summary['updated']} "
        f"refreshed_abstract={summary['refreshed_abstract']} refreshed_keywords={summary['refreshed_keywords']}"
    )


if __name__ == "__main__":
    main()
