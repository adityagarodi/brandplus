"""
BRANDPULSE - Keyword Analytics Service
Extracts high-frequency positive and negative keywords/buzzwords from social media posts.
Operates completely offline using rule-based frequency analysis and stopword filtering.
"""

import re
from collections import Counter
from typing import Dict, List, Any, Optional, Set

# Comprehensive list of standard English stopwords to exclude from keyword extraction
STOPWORDS: Set[str] = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are",
    "aren't", "as", "at", "be", "because", "been", "before", "being", "below", "between", "both",
    "but", "by", "can", "can't", "cannot", "could", "couldn't", "did", "didn't", "do", "does",
    "doesn't", "doing", "don't", "down", "during", "each", "few", "for", "from", "further", "had",
    "hadn't", "has", "hasn't", "have", "haven't", "having", "he", "he'd", "he'll", "he's", "her",
    "here", "here's", "hers", "herself", "him", "himself", "his", "how", "how's", "i", "i'd", "i'll",
    "i'm", "i've", "if", "in", "into", "is", "isn't", "it", "it's", "its", "itself", "let's", "me",
    "more", "most", "mustn't", "my", "myself", "no", "nor", "not", "of", "off", "on", "once", "only",
    "or", "other", "ought", "our", "ours", "ourselves", "out", "over", "own", "same", "shan't", "she",
    "she'd", "she'll", "she's", "should", "shouldn't", "so", "some", "such", "than", "that", "that's",
    "the", "their", "theirs", "them", "themselves", "then", "there", "there's", "these", "they",
    "they'd", "they'll", "they're", "they've", "this", "those", "through", "to", "too", "under",
    "until", "up", "very", "was", "wasn't", "we", "we'd", "we'll", "we're", "we've", "were",
    "weren't", "what", "what's", "when", "when's", "where", "where's", "which", "while", "who",
    "who's", "whom", "why", "why's", "with", "won't", "would", "wouldn't", "you", "you'd", "you'll",
    "you're", "you've", "your", "yours", "yourself", "yourselves", "just", "really", "also", "get",
    "got", "new", "today", "day", "still", "even", "much", "many", "well", "back", "now", "see",
    "make", "made", "like", "one", "two", "first", "last", "since", "take", "going", "know"
}


def _tokenize_text(text: str, exclude_words: Optional[Set[str]] = None) -> List[str]:
    """
    Cleans raw text and returns meaningful word tokens with length >= 3.
    """
    if not text:
        return []

    # 1. Strip URLs and user handles
    cleaned = re.sub(r"https?://\S+|www\.\S+", "", text)
    cleaned = re.sub(r"@\w+", "", cleaned)

    # 2. Extract alphabetical words
    words = re.findall(r"\b[a-zA-Z]{3,}\b", cleaned.lower())

    # 3. Filter stopwords and brand names
    filter_set = STOPWORDS.union(exclude_words or set())
    return [w for w in words if w not in filter_set]


def extract_top_keywords(
    posts: List[Dict[str, Any]],
    brand_name: Optional[str] = None,
    top_n: int = 6
) -> Dict[str, Any]:
    """
    Extracts the most frequent keywords from positive and negative posts.

    Parameters:
        posts: List of post dictionaries (containing 'post_text'/'text' and 'sentiment'/'sentiment_label').
        brand_name: Optional brand name to exclude from keyword tokens (e.g. 'Apple').
        top_n: Maximum number of top keywords to return per category.

    Returns:
        {
            "positive_keywords": [{"word": str, "count": int}],
            "negative_keywords": [{"word": str, "count": int}],
            "all_keywords": [{"word": str, "count": int}]
        }
    """
    if not posts:
        return {
            "positive_keywords": [],
            "negative_keywords": [],
            "all_keywords": []
        }

    # Brand terms to exclude
    exclude_brand: Set[str] = set()
    if brand_name:
        exclude_brand.update(brand_name.lower().split())

    pos_tokens: List[str] = []
    neg_tokens: List[str] = []
    all_tokens: List[str] = []

    for post in posts:
        text = post.get("post_text") or post.get("text", "")
        sentiment = post.get("sentiment") or post.get("sentiment_label", "Neutral")
        tokens = _tokenize_text(text, exclude_words=exclude_brand)

        all_tokens.extend(tokens)
        if sentiment == "Positive":
            pos_tokens.extend(tokens)
        elif sentiment == "Negative":
            neg_tokens.extend(tokens)

    # Count frequencies
    pos_counts = Counter(pos_tokens).most_common(top_n)
    neg_counts = Counter(neg_tokens).most_common(top_n)
    all_counts = Counter(all_tokens).most_common(top_n)

    return {
        "positive_keywords": [{"word": w, "count": c} for w, c in pos_counts],
        "negative_keywords": [{"word": w, "count": c} for w, c in neg_counts],
        "all_keywords": [{"word": w, "count": c} for w, c in all_counts]
    }

