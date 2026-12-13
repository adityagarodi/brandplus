"""
BRANDPULSE - Smart Insights Service
Generates rule-based, automated textual insights and reputation risk assessments
from sentiment analysis metrics. Fully offline and deterministic (no paid AI APIs required).
"""

from typing import Dict, Any, List, Optional


def generate_smart_insights(
    data: Dict[str, Any],
    brand_name: Optional[str] = None
) -> Dict[str, Any]:
    """
    Evaluates aggregated sentiment metrics and returns structured, rule-based text insights.

    Parameters:
        data: Dictionary containing summary metrics or session object
              (e.g., total_posts, positive_count, negative_count, neutral_count,
               positive_pct, negative_pct, neutral_pct, avg_compound, brand_health_score).
        brand_name: Optional brand name to personalize the insights.

    Returns:
        {
            "overall_sentiment": "Positive" | "Negative" | "Neutral",
            "positive_pct": float,
            "negative_pct": float,
            "neutral_pct": float,
            "risk_level": "Low" | "Medium" | "High",
            "risk_badge_class": str,
            "sentiment_badge_class": str,
            "headline": str,
            "summary_text": str,
            "recommendations": List[str]
        }
    """
    # 1. Extract or compute total posts
    total_posts = int(data.get("total_posts") or 0)
    pos_count = int(data.get("positive_count") or 0)
    neg_count = int(data.get("negative_count") or 0)
    neu_count = int(data.get("neutral_count") or 0)

    # 2. Extract or compute percentages
    if total_posts > 0:
        pos_pct = float(data.get("positive_pct") if data.get("positive_pct") is not None else round((pos_count / total_posts) * 100.0, 1))
        neg_pct = float(data.get("negative_pct") if data.get("negative_pct") is not None else round((neg_count / total_posts) * 100.0, 1))
        neu_pct = float(data.get("neutral_pct") if data.get("neutral_pct") is not None else round((neu_count / total_posts) * 100.0, 1))
    else:
        pos_pct = 0.0
        neg_pct = 0.0
        neu_pct = 0.0

    name_label = brand_name or data.get("brand_name") or "the brand"

    # 3. Determine Overall Brand Sentiment
    # Rules:
    # - If positive is highest and >= 40% (or >= 50%): Positive
    # - If negative is highest and >= 25% (or >= 30%): Negative
    # - Otherwise: Neutral
    if total_posts == 0:
        overall_sentiment = "Neutral"
    elif pos_pct >= 50.0 or (pos_pct > neg_pct and pos_pct >= 40.0):
        overall_sentiment = "Positive"
    elif neg_pct >= 30.0 or (neg_pct > pos_pct and neg_pct >= 25.0):
        overall_sentiment = "Negative"
    elif neu_pct >= 50.0 or (neu_pct >= pos_pct and neu_pct >= neg_pct):
        overall_sentiment = "Neutral"
    elif pos_pct >= neg_pct:
        overall_sentiment = "Positive"
    else:
        overall_sentiment = "Negative"

    # 4. Determine Risk Level: Low, Medium, or High
    # Rules:
    # - High: Negative sentiment is prominent (>= 35% or > positive and >= 25%)
    # - Medium: Negative sentiment is moderate (>= 15% and < 35%)
    # - Low: Negative sentiment is low (< 15%) and positive sentiment is stable
    if total_posts == 0:
        risk_level = "Low"
    elif neg_pct >= 35.0 or (neg_pct >= 25.0 and neg_pct > pos_pct):
        risk_level = "High"
    elif neg_pct >= 15.0:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    # 5. Generate Text Insight Headline
    # Strict alignment with user requirements:
    # - If positive sentiment is high:
    #   "Public sentiment toward the brand is predominantly positive."
    # - If negative sentiment is high:
    #   "The brand is receiving a significant amount of negative feedback and may require attention."
    # - If neutral sentiment is high:
    #   "Most discussions are informational or neutral in nature."
    if total_posts == 0:
        headline = "No social media discussions currently recorded for analysis."
        summary_text = "Analyze a brand to inspect public sentiment trends and generate automated insights."
    elif overall_sentiment == "Positive":
        headline = "Public sentiment toward the brand is predominantly positive."
        summary_text = (
            f"Favorable mentions represent {pos_pct}% of analyzed posts for {name_label}, "
            f"reflecting strong audience approval and healthy customer satisfaction."
        )
    elif overall_sentiment == "Negative":
        headline = "The brand is receiving a significant amount of negative feedback and may require attention."
        summary_text = (
            f"Critical posts account for {neg_pct}% of total volume for {name_label}. "
            "High negative sentiment indicates friction points that may impact brand perception."
        )
    else:  # Neutral
        headline = "Most discussions are informational or neutral in nature."
        summary_text = (
            f"Neutral statements comprise {neu_pct}% of audience activity for {name_label}. "
            "Conversations primarily consist of news updates, factual queries, and general announcements."
        )

    # 6. Generate Actionable Recommendations
    recommendations: List[str] = []
    if risk_level == "High":
        recommendations.append("Conduct an urgent audit of negative posts to identify recurring product or service complaints.")
        recommendations.append("Engage customer support teams to respond directly to public grievances.")
        recommendations.append("Monitor sentiment trajectory over the next 48 hours to confirm recovery.")
    elif risk_level == "Medium":
        recommendations.append("Review feedback trends to prevent moderate customer concerns from escalating.")
        recommendations.append("Amplify positive brand initiatives and address unresolved inquiries.")
        recommendations.append("Evaluate competitor benchmarks to identify differentiation opportunities.")
    else:  # Low
        recommendations.append("Sustain current marketing strategy and maintain strong user engagement.")
        recommendations.append("Feature positive user feedback and testimonials in marketing campaigns.")
        recommendations.append("Continue periodic sentiment monitoring to uphold strong reputation standards.")

    # 7. Helper CSS classes for UI rendering
    risk_badge_class = {
        "Low": "badge-risk-low",
        "Medium": "badge-risk-medium",
        "High": "badge-risk-high"
    }.get(risk_level, "badge-risk-low")

    sentiment_badge_class = {
        "Positive": "badge-positive",
        "Negative": "badge-negative",
        "Neutral": "badge-neutral"
    }.get(overall_sentiment, "badge-neutral")

    return {
        "overall_sentiment": overall_sentiment,
        "positive_pct": pos_pct,
        "negative_pct": neg_pct,
        "neutral_pct": neu_pct,
        "risk_level": risk_level,
        "risk_badge_class": risk_badge_class,
        "sentiment_badge_class": sentiment_badge_class,
        "headline": headline,
        "summary_text": summary_text,
        "recommendations": recommendations,
        "brand_name": name_label,
    }


# Backwards compatibility alias / class wrapper
class InsightsService:
    @staticmethod
    def generate_insights(data: Dict[str, Any], brand_name: Optional[str] = None) -> Dict[str, Any]:
        return generate_smart_insights(data, brand_name)

