"""
BRANDPULSE - Social Media Data Collection Service
Fetches brand-related posts via the Twitter/X API using Tweepy.
Includes a fully automated DEMO MODE that loads realistic sample data
from data/sample_data.csv whenever API credentials are missing or rate-limited.
"""

import os
import random
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any, Tuple
import pandas as pd
from dotenv import load_dotenv

# Base directory path of the brandpulse project
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env file
load_dotenv(BASE_DIR / ".env")

# Sample data path
SAMPLE_DATA_FILE = BASE_DIR / "data" / "sample_data.csv"

# Safe import of Tweepy
try:
    import tweepy
    TWEEPY_INSTALLED = True
except ImportError:
    TWEEPY_INSTALLED = False


def _get_twitter_client():
    """
    Initializes and returns an authenticated Tweepy Client using environment variables.
    Returns None if credentials are not configured or Tweepy is not installed.
    """
    if not TWEEPY_INSTALLED:
        return None

    # Load credentials strictly from environment variables - NEVER hardcoded
    bearer_token = os.getenv("TWITTER_BEARER_TOKEN", "").strip()
    api_key = os.getenv("TWITTER_API_KEY", "").strip()
    api_secret = os.getenv("TWITTER_API_SECRET", "").strip()
    access_token = os.getenv("TWITTER_ACCESS_TOKEN", "").strip()
    access_secret = os.getenv("TWITTER_ACCESS_TOKEN_SECRET", "").strip()

    # Bearer token is the minimum requirement for Twitter API v2 endpoints
    if not bearer_token:
        return None

    try:
        client = tweepy.Client(
            bearer_token=bearer_token,
            consumer_key=api_key or None,
            consumer_secret=api_secret or None,
            access_token=access_token or None,
            access_token_secret=access_secret or None,
            wait_on_rate_limit=False,
        )
        return client
    except Exception as e:
        print(f"[Warning] Failed to initialize Twitter API Client: {e}")
        return None


def _load_demo_posts(brand_name: str, max_results: int = 20) -> List[Dict[str, Any]]:
    """
    DEMO MODE: Loads realistic sample posts from data/sample_data.csv.
    If the brand is not found in the CSV, generates realistic synthetic social posts
    so the application works seamlessly for any searched brand.
    """
    demo_posts = []

    # 1. Try reading from data/sample_data.csv using pandas
    if SAMPLE_DATA_FILE.exists():
        try:
            df = pd.read_csv(SAMPLE_DATA_FILE)

            text_col = "post_text" if "post_text" in df.columns else "text"
            user_col = "username" if "username" in df.columns else "author"
            source_col = "source" if "source" in df.columns else "platform"
            date_col = "created_at" if "created_at" in df.columns else "created_date"

            # Filter for brand in 'brand' column if present
            if "brand" in df.columns:
                matched = df[df["brand"].astype(str).str.lower() == brand_name.lower()]
                if matched.empty:
                    matched = df[df[text_col].astype(str).str.contains(brand_name, case=False, na=False)]
            else:
                matched = df[df[text_col].astype(str).str.contains(brand_name, case=False, na=False)]

            for _, row in matched.head(max_results).iterrows():
                username = str(row.get(user_col, "social_user"))
                if not username.startswith("@"):
                    username = f"@{username}"

                post_text = str(row.get(text_col, ""))
                created_date = str(row.get(date_col, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                source_val = str(row.get(source_col, "Demo Data"))

                demo_posts.append({
                    "brand": brand_name,
                    "text": post_text,
                    "post_text": post_text,
                    "username": username,
                    "author": username,
                    "created_at": created_date,
                    "created_date": created_date,
                    "source": "Demo Data",
                    "platform": "Demo Data",
                    "likes": int(row.get("likes", 0)) if "likes" in row else 10,
                    "retweets": int(row.get("retweets", 0)) if "retweets" in row else 2,
                })

            if demo_posts:
                return demo_posts

        except Exception as e:
            print(f"[Warning] Could not parse sample_data.csv: {e}")

    # 2. Dynamic generation fallback for any arbitrary brand name
    templates = [
        (
            "positive",
            [
                f"Just tried the latest from {brand_name}! Outstanding quality and user experience. Highly recommend! 🔥",
                f"The customer support team at {brand_name} was super helpful today. Issue fixed in minutes! 👏",
                f"I have been using {brand_name} for months now and it is easily the best product in its category.",
                f"Huge shoutout to {brand_name} for releasing such a fast and reliable update today. ❤️",
                f"Impressive build quality and sleek design from {brand_name}. Worth every penny.",
            ],
        ),
        (
            "negative",
            [
                f"Very disappointed with the new {brand_name} update. It keeps lagging and crashing constantly.",
                f"Customer service from {brand_name} is terrible. Been waiting 4 days for a response! 😡",
                f"My {brand_name} order arrived broken right out of the box. Extremely poor quality control.",
                f"The latest price increase for {brand_name} makes no sense. Canceling my subscription.",
                f"Why did {brand_name} remove the most useful feature? Worst decision ever.",
            ],
        ),
        (
            "neutral",
            [
                f"Checking out the quarterly financial report released by {brand_name} this morning.",
                f"Anyone know what time the {brand_name} press announcement is scheduled for?",
                f"Comparing technical specifications between {brand_name} and their competitors.",
                f"Official press release: {brand_name} confirms new expansion into international markets.",
                f"Has anyone tested the latest firmware version released for {brand_name}?",
            ],
        ),
    ]

    authors = [
        "tech_insider", "daily_buyer", "reviewer_dan", "sarah_m", "market_pulse",
        "alex_codes", "gadget_guy", "retail_analyst", "claire_t", "sam_travels"
    ]

    now = datetime.now()
    for i in range(max_results):
        _, text_pool = random.choice(templates)
        post_text = random.choice(text_pool)
        user = f"@{random.choice(authors)}_{random.randint(10, 99)}"
        created_time = (now - timedelta(hours=random.randint(1, 48), minutes=random.randint(0, 59))).strftime("%Y-%m-%d %H:%M:%S")

        demo_posts.append({
            "brand": brand_name,
            "text": post_text,
            "post_text": post_text,
            "username": user,
            "author": user,
            "created_at": created_time,
            "created_date": created_time,
            "source": "Demo Data",
            "platform": "Demo Data",
            "likes": random.randint(10, 1400),
            "retweets": random.randint(2, 320),
        })

    return demo_posts


# ------------------------------------------------------------------------------
# Primary Function: fetch_brand_posts(brand_name, max_results=20)
# ------------------------------------------------------------------------------
def fetch_brand_posts(brand_name: str, max_results: int = 20) -> List[Dict[str, Any]]:
    """
    Searches for social media posts containing the specified brand name.

    1. Attempts live retrieval via Twitter / X API v2 (Tweepy) if credentials exist in .env.
    2. Collects:
       - Post text
       - Username (if available)
       - Created date
       - Source / platform ('Twitter API' or 'Demo Data')
    3. If credentials are missing or API request fails, automatically falls back to DEMO MODE
       (data/sample_data.csv) and marks the data source clearly as 'Demo Data'.
    4. Returns a clean list of Python dictionaries.
    """
    brand_name = (brand_name or "").strip()
    if not brand_name:
        return []

    max_results = min(max(max_results, 5), 100)

    # Step 1: Check for Twitter API Client
    client = _get_twitter_client()

    if client:
        try:
            query = f'"{brand_name}" -is:retweet lang:en'
            response = client.search_recent_tweets(
                query=query,
                max_results=max_results,
                tweet_fields=["created_at", "public_metrics", "author_id"],
                expansions=["author_id"],
                user_fields=["username"],
            )

            if response and response.data:
                # Build username lookup
                users = {}
                if response.includes and "users" in response.includes:
                    users = {u.id: u.username for u in response.includes["users"]}

                live_posts = []
                for tweet in response.data[:max_results]:
                    metrics = tweet.public_metrics or {}
                    raw_user = users.get(tweet.author_id, f"user_{tweet.author_id}")
                    username = f"@{raw_user}" if not raw_user.startswith("@") else raw_user
                    created = (
                        tweet.created_at.strftime("%Y-%m-%d %H:%M:%S")
                        if tweet.created_at
                        else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    )

                    live_posts.append({
                        "brand": brand_name,
                        "text": tweet.text,
                        "post_text": tweet.text,
                        "username": username,
                        "author": username,
                        "created_at": created,
                        "created_date": created,
                        "source": "Twitter API",
                        "platform": "Twitter / X",
                        "likes": metrics.get("like_count", 0),
                        "retweets": metrics.get("retweet_count", 0),
                    })

                if live_posts:
                    return live_posts

        except Exception as e:
            # Handles 401 Unauthorized, 403 Forbidden, 429 RateLimit, etc.
            print(f"[Info] Twitter API fetch failed: {e}. Switching automatically to DEMO MODE.")

    # Step 2: DEMO MODE Fallback
    print(f"[Info] Running in DEMO MODE for brand '{brand_name}' using sample dataset.")
    return _load_demo_posts(brand_name, max_results)


# ------------------------------------------------------------------------------
# Class wrapper for existing controller compatibility
# ------------------------------------------------------------------------------
class SocialMediaService:
    """Wrapper class used by app.py and database seeding."""

    def __init__(self):
        self.client = _get_twitter_client()

    def fetch_posts(self, brand: str, count: int = 25, prefer_live: bool = False) -> Tuple[List[Dict[str, Any]], str]:
        posts = fetch_brand_posts(brand, max_results=count)
        source_label = posts[0].get("source", "Demo Data") if posts else "Demo Data"
        return posts, source_label
