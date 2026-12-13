"""
BRANDPULSE - Sentiment Analysis Service Module
Uses NLTK VADER (Valence Aware Dictionary and sEntiment Reasoner)
for social media sentiment analysis and brand reputation tracking.
"""

import re
from typing import Dict, List, Any, Union
import nltk
from nltk.sentiment.vader import SentimentIntensityAnalyzer
from services.insights_service import generate_smart_insights
from services.keyword_service import extract_top_keywords

# ------------------------------------------------------------------------------
# 1. Automatic NLTK Resource Download
# ------------------------------------------------------------------------------
# Ensure the VADER lexicon is downloaded and ready for use
try:
    nltk.data.find("sentiment/vader_lexicon.zip")
except LookupError:
    nltk.download("vader_lexicon", quiet=True)

# Initialize the VADER Sentiment Intensity Analyzer
_analyzer = SentimentIntensityAnalyzer()


# ------------------------------------------------------------------------------
# Text Preprocessing Helper
# ------------------------------------------------------------------------------
def preprocess_text(text: Union[str, None]) -> str:
    """
    Cleans raw social media text before sentiment analysis.
    - Handles empty or None values
    - Removes unnecessary URLs (http, https, www)
    - Removes user handles (@username)
    - Converts hashtags into regular words (#Apple -> Apple) to preserve semantic meaning
    - Normalizes extra spaces and tabs
    - Preserves case, punctuation, and emojis which VADER uses for intensity
    """
    if not text:
        return ""

    if not isinstance(text, str):
        text = str(text)

    # 1. Remove URLs
    cleaned = re.sub(r"https?://\S+|www\.\S+", "", text)

    # 2. Remove Twitter/X user mentions (@username)
    cleaned = re.sub(r"@\w+", "", cleaned)

    # 3. Clean hashtags by keeping the keyword (#innovation -> innovation)
    cleaned = re.sub(r"#(\w+)", r"\1", cleaned)

    # 4. Remove excessive whitespace and trim
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    return cleaned


# ------------------------------------------------------------------------------
# 2. analyze_sentiment(text)
# ------------------------------------------------------------------------------
def analyze_sentiment(text: str) -> Dict[str, Any]:
    """
    Analyzes the sentiment of a single piece of text using VADER.

    Classification Rules:
    - Compound score >= 0.05  --> Positive
    - Compound score <= -0.05 --> Negative
    - Otherwise              --> Neutral

    Returns a dictionary with:
    {
        "sentiment": "Positive/Negative/Neutral",
        "compound_score": float,
        "positive_score": float,
        "negative_score": float,
        "neutral_score": float
    }
    """
    # Preprocess and clean text
    cleaned = preprocess_text(text)

    # Handle empty text edge case
    if not cleaned:
        return {
            "sentiment": "Neutral",
            "compound_score": 0.0,
            "positive_score": 0.0,
            "negative_score": 0.0,
            "neutral_score": 1.0,
            # Helper aliases for backwards compatibility
            "sentiment_label": "Neutral",
            "pos_score": 0.0,
            "neu_score": 1.0,
            "neg_score": 0.0,
            "cleaned_text": "",
            "original_text": text or "",
        }

    # Compute polarity scores with VADER
    scores = _analyzer.polarity_scores(cleaned)

    compound = round(scores["compound"], 3)
    pos = round(scores["pos"], 3)
    neu = round(scores["neu"], 3)
    neg = round(scores["neg"], 3)

    # Apply VADER classification thresholds
    if compound >= 0.05:
        sentiment = "Positive"
    elif compound <= -0.05:
        sentiment = "Negative"
    else:
        sentiment = "Neutral"

    return {
        "sentiment": sentiment,
        "compound_score": compound,
        "positive_score": pos,
        "negative_score": neg,
        "neutral_score": neu,
        # Helper aliases for templates & database compatibility
        "sentiment_label": sentiment,
        "pos_score": pos,
        "neu_score": neu,
        "neg_score": neg,
        "cleaned_text": cleaned,
        "original_text": text,
    }


# ------------------------------------------------------------------------------
# 3. analyze_posts(posts)
# ------------------------------------------------------------------------------
def analyze_posts(posts: List[Union[Dict[str, Any], str]]) -> Dict[str, Any]:
    """
    Processes a list of social media posts, performs sentiment analysis on each,
    and returns comprehensive aggregated results and brand metrics.

    Parameters:
        posts: List of dictionaries (with 'text' or 'post_text' keys) or list of strings.

    Returns:
        {
            "summary": {
                "total_posts": int,
                "positive_count": int,
                "negative_count": int,
                "neutral_count": int,
                "positive_pct": float,
                "negative_pct": float,
                "neutral_pct": float,
                "avg_compound": float,
                "brand_health_score": float (0 to 100 scale)
            },
            "analyzed_posts": List[Dict]
        }
    """
    if not posts:
        return {
            "summary": {
                "total_posts": 0,
                "positive_count": 0,
                "negative_count": 0,
                "neutral_count": 0,
                "positive_pct": 0.0,
                "negative_pct": 0.0,
                "neutral_pct": 0.0,
                "avg_compound": 0.0,
                "brand_health_score": 50.0,
            },
            "analyzed_posts": [],
        }

    analyzed_posts = []
    pos_count = 0
    neg_count = 0
    neu_count = 0
    compound_sum = 0.0

    for item in posts:
        # Support both dictionary format and plain string format
        if isinstance(item, dict):
            raw_text = item.get("text") or item.get("post_text") or ""
            post_data = dict(item)
        else:
            raw_text = str(item)
            post_data = {"text": raw_text}

        # Analyze the post text
        result = analyze_sentiment(raw_text)

        # Merge analysis metrics into post record
        post_data["post_text"] = raw_text
        post_data["cleaned_text"] = result["cleaned_text"]
        post_data["sentiment"] = result["sentiment"]
        post_data["sentiment_label"] = result["sentiment"]
        post_data["compound_score"] = result["compound_score"]
        post_data["positive_score"] = result["positive_score"]
        post_data["negative_score"] = result["negative_score"]
        post_data["neutral_score"] = result["neutral_score"]
        post_data["pos_score"] = result["positive_score"]
        post_data["neu_score"] = result["neutral_score"]
        post_data["neg_score"] = result["negative_score"]

        analyzed_posts.append(post_data)

        # Update tally counts
        if result["sentiment"] == "Positive":
            pos_count += 1
        elif result["sentiment"] == "Negative":
            neg_count += 1
        else:
            neu_count += 1

        compound_sum += result["compound_score"]

    total = len(analyzed_posts)
    avg_compound = round(compound_sum / total, 3) if total > 0 else 0.0

    # Calculate percentages
    pos_pct = round((pos_count / total) * 100.0, 1) if total > 0 else 0.0
    neg_pct = round((neg_count / total) * 100.0, 1) if total > 0 else 0.0
    neu_pct = round((neu_count / total) * 100.0, 1) if total > 0 else 0.0

    # Brand Health Score normalized between 0.0 and 100.0
    # A compound score of -1.0 maps to 0, 0.0 maps to 50, and +1.0 maps to 100
    health_score = round(((avg_compound + 1.0) / 2.0) * 100.0, 1)
    health_score = max(0.0, min(100.0, health_score))

    summary = {
        "total_posts": total,
        "positive_count": pos_count,
        "negative_count": neg_count,
        "neutral_count": neu_count,
        "positive_pct": pos_pct,
        "negative_pct": neg_pct,
        "neutral_pct": neu_pct,
        "avg_compound": avg_compound,
        "brand_health_score": health_score,
    }

    # Generate rule-based Smart Insights
    insights = generate_smart_insights(summary)
    summary["insights"] = insights

    # Extract top sentiment keywords (positive drivers vs. negative complaints)
    keywords = extract_top_keywords(analyzed_posts, top_n=6)
    summary["keywords"] = keywords

    return {
        "summary": summary,
        "insights": insights,
        "keywords": keywords,
        "analyzed_posts": analyzed_posts,
    }


# ------------------------------------------------------------------------------
# Class wrapper for object-oriented usage across existing controllers
# ------------------------------------------------------------------------------
class SentimentService:
    """Wrapper class providing object-oriented access to sentiment analysis functions."""

    def __init__(self):
        self.analyzer = _analyzer

    def analyze_single_text(self, text: str) -> Dict[str, Any]:
        """Wrapper around analyze_sentiment."""
        return analyze_sentiment(text)

    def analyze_batch(self, posts: List[Union[Dict[str, Any], str]]) -> Dict[str, Any]:
        """Wrapper around analyze_posts."""
        return analyze_posts(posts)
