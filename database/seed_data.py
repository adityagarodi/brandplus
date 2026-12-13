"""
Database Seeding Script for BRANDPULSE
Pre-populates the SQLite database with diverse brand audits
(Apple, Tesla, Nike, Samsung, Starbucks, Amazon)
so the dashboard and history pages have rich data out-of-the-box.
"""

from config.config import Config
from database.database import init_db, save_analysis, get_recent_searches
from services.social_media_service import SocialMediaService
from services.sentiment_service import SentimentService


def seed_database():
    print("[*] Initializing BRANDPULSE SQLite Database...")
    init_db()

    social_service = SocialMediaService()
    sentiment_service = SentimentService()

    demo_brands = ["Apple", "Tesla", "Nike", "Samsung", "Starbucks", "Amazon"]

    print(f"[*] Pre-seeding sentiment analyses for {len(demo_brands)} brands...")

    for brand in demo_brands:
        posts, source = social_service.fetch_posts(brand=brand, count=15)
        if posts:
            res = sentiment_service.analyze_batch(posts)
            search_id = save_analysis(
                brand_name=brand,
                summary=res["summary"],
                posts=res["analyzed_posts"],
                data_source=source,
            )
            print(f"  -> Seeded {brand}: {len(posts)} posts analyzed (Search ID: #{search_id})")

    history = get_recent_searches(limit=20)
    print(f"[+] Seeding complete! Total history records stored: {len(history)}")


if __name__ == "__main__":
    seed_database()

