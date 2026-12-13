"""
Automated Test Suite for BRANDPULSE Project
Tests the NLP VADER sentiment engine, database CRUD, social media retrieval, and Flask routes.
Run with: python -m unittest tests/test_brandpulse.py
"""

import unittest
from services.sentiment_service import analyze_sentiment, analyze_posts, preprocess_text
from services.insights_service import generate_smart_insights
from services.social_media_service import SocialMediaService
from database.database import init_db, save_analysis, get_search_by_id, get_recent_searches
from app import app


class TestSentimentService(unittest.TestCase):
    """Unit tests for NLP sentiment analysis functions."""

    def test_positive_classification(self):
        text = "This product is absolutely wonderful and exceeded all my expectations!"
        result = analyze_sentiment(text)
        self.assertEqual(result["sentiment"], "Positive")
        self.assertGreaterEqual(result["compound_score"], 0.05)
        self.assertGreater(result["positive_score"], 0.0)

    def test_negative_classification(self):
        text = "Extremely terrible experience. Defective hardware and awful customer support."
        result = analyze_sentiment(text)
        self.assertEqual(result["sentiment"], "Negative")
        self.assertLessEqual(result["compound_score"], -0.05)
        self.assertGreater(result["negative_score"], 0.0)

    def test_neutral_classification(self):
        text = "The package will be dispatched on Thursday afternoon."
        result = analyze_sentiment(text)
        self.assertEqual(result["sentiment"], "Neutral")
        self.assertTrue(-0.05 < result["compound_score"] < 0.05)

    def test_text_preprocessing(self):
        dirty = "   Check out the #Tesla update at https://tesla.com @elonmusk !!!   "
        cleaned = preprocess_text(dirty)
        self.assertNotIn("https://", cleaned)
        self.assertNotIn("@elonmusk", cleaned)
        self.assertIn("Tesla", cleaned)
        self.assertEqual(cleaned, "Check out the Tesla update at !!!")

    def test_empty_text_handling(self):
        result = analyze_sentiment("")
        self.assertEqual(result["sentiment"], "Neutral")
        self.assertEqual(result["compound_score"], 0.0)

    def test_batch_analyze_posts(self):
        posts = [
            {"author": "@user1", "text": "Loving my new phone! Incredible display."},
            {"author": "@user2", "text": "Completely broken and lagging after update. Terrible."},
            {"author": "@user3", "text": "The company announced their earnings call date."}
        ]
        result = analyze_posts(posts)
        summary = result["summary"]
        self.assertEqual(summary["total_posts"], 3)
        self.assertEqual(summary["positive_count"], 1)
        self.assertEqual(summary["negative_count"], 1)
        self.assertEqual(summary["neutral_count"], 1)
        self.assertGreaterEqual(summary["brand_health_score"], 0.0)
        self.assertLessEqual(summary["brand_health_score"], 100.0)


class TestSocialMediaService(unittest.TestCase):
    """Tests for data retrieval and offline fallback generator."""

    def setUp(self):
        self.service = SocialMediaService()

    def test_sample_csv_retrieval(self):
        posts, source = self.service.fetch_posts("Apple", count=5)
        self.assertGreater(len(posts), 0)
        self.assertIn("Apple", posts[0]["brand"])
        self.assertEqual(source, "Demo Data")

    def test_simulation_fallback(self):
        posts, source = self.service.fetch_posts("UnseenTestBrand123", count=5)
        self.assertEqual(len(posts), 5)
        self.assertEqual(source, "Demo Data")
        self.assertIn("UnseenTestBrand123", posts[0]["text"])


class TestDatabaseOperations(unittest.TestCase):
    """Tests for SQLite database operations and persistence."""

    def setUp(self):
        init_db()

    def test_save_and_retrieve_analysis(self):
        summary = {
            "total_posts": 2,
            "positive_count": 1,
            "neutral_count": 1,
            "negative_count": 0,
            "positive_pct": 50.0,
            "neutral_pct": 50.0,
            "negative_pct": 0.0,
            "avg_compound": 0.45,
            "brand_health_score": 72.5
        }
        posts = [
            {
                "author": "@test_user",
                "text": "Great quality!",
                "sentiment_label": "Positive",
                "pos_score": 0.6,
                "neu_score": 0.4,
                "neg_score": 0.0,
                "compound_score": 0.62,
                "likes": 10,
                "retweets": 2,
                "created_at": "2026-11-09 12:00:00"
            }
        ]

        search_id = save_analysis("TestBrand", summary, posts, "Test Source")
        self.assertIsInstance(search_id, int)

        retrieved = get_search_by_id(search_id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved["brand_name"], "TestBrand")
        self.assertEqual(len(retrieved["posts"]), 1)


class TestFlaskEndpoints(unittest.TestCase):
    """Tests for web routes and API responses."""

    def setUp(self):
        self.client = app.test_client()

    def test_home_dashboard_status(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

    def test_analyze_page_get(self):
        response = self.client.get("/analyze")
        self.assertEqual(response.status_code, 200)

    def test_history_page_get(self):
        response = self.client.get("/history")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Analysis History", response.get_data(as_text=True))
        self.assertIn("Total Posts", response.get_data(as_text=True))

    def test_history_page_with_query_params(self):
        response = self.client.get("/history?search=Apple&sort=oldest")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Analysis History", response.get_data(as_text=True))

    def test_export_csv_endpoint(self):
        response = self.client.get("/api/export")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response.headers.get("Content-Type", ""))

    def test_api_analyze_success(self):
        import json
        response = self.client.post(
            "/api/analyze",
            data=json.dumps({"brand_name": "Nike", "max_results": 5}),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 201)
        data = response.get_json()
        self.assertEqual(data["status"], "success")
        self.assertIn("search_id", data)
        self.assertIn("summary", data)

    def test_api_analyze_validation_error(self):
        import json
        response = self.client.post(
            "/api/analyze",
            data=json.dumps({"max_results": 5}),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["status"], "error")

    def test_api_dashboard_endpoint(self):
        response = self.client.get("/api/dashboard")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "success")
        self.assertIn("global_statistics", data)

    def test_api_history_endpoint(self):
        response = self.client.get("/api/history?limit=10")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "success")
        self.assertIn("data", data)
        self.assertIsInstance(data["data"], list)

    def test_api_history_pagination_and_search(self):
        # Test pagination params
        response = self.client.get("/api/history?limit=2&page=1&sort=newest")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "success")
        self.assertIn("total", data)
        self.assertIn("total_pages", data)
        self.assertEqual(data["page"], 1)
        self.assertEqual(data["limit"], 2)
        self.assertLessEqual(len(data["data"]), 2)

        # Test search filter
        response_search = self.client.get("/api/history?search=Apple")
        self.assertEqual(response_search.status_code, 200)
        search_data = response_search.get_json()
        for item in search_data["data"]:
            self.assertIn("apple", item["brand_name"].lower())

    def test_api_session_details_endpoint(self):
        # Fetch latest history item to get a valid session ID
        hist_resp = self.client.get("/api/history?limit=1")
        data = hist_resp.get_json()
        if data["data"]:
            session_id = data["data"][0]["id"]
            response = self.client.get(f"/api/session/{session_id}")
            self.assertEqual(response.status_code, 200)
            session_data = response.get_json()
            self.assertEqual(session_data["status"], "success")
            self.assertIn("session", session_data)
            self.assertEqual(session_data["session"]["id"], session_id)
            self.assertIn("posts", session_data["session"])

    def test_api_session_details_404(self):
        response = self.client.get("/api/session/9999999")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()["status"], "error")

    def test_single_sentiment_form_post(self):
        response = self.client.post("/analyze", data={
            "action_type": "single_text",
            "custom_text": "Customer service was brilliant!"
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("Positive", response.get_data(as_text=True))


class TestSmartInsightsService(unittest.TestCase):
    """Unit tests for rule-based Smart Insights and risk assessment."""

    def test_high_positive_insights(self):
        summary = {
            "total_posts": 20,
            "positive_count": 14,
            "negative_count": 2,
            "neutral_count": 4,
            "positive_pct": 70.0,
            "negative_pct": 10.0,
            "neutral_pct": 20.0,
        }
        insights = generate_smart_insights(summary, brand_name="Tesla")
        self.assertEqual(insights["overall_sentiment"], "Positive")
        self.assertEqual(insights["risk_level"], "Low")
        self.assertEqual(insights["headline"], "Public sentiment toward the brand is predominantly positive.")
        self.assertEqual(insights["positive_pct"], 70.0)
        self.assertEqual(insights["negative_pct"], 10.0)
        self.assertEqual(insights["neutral_pct"], 20.0)
        self.assertGreater(len(insights["recommendations"]), 0)

    def test_high_negative_insights(self):
        summary = {
            "total_posts": 20,
            "positive_count": 3,
            "negative_count": 12,
            "neutral_count": 5,
            "positive_pct": 15.0,
            "negative_pct": 60.0,
            "neutral_pct": 25.0,
        }
        insights = generate_smart_insights(summary, brand_name="DefectiveBrand")
        self.assertEqual(insights["overall_sentiment"], "Negative")
        self.assertEqual(insights["risk_level"], "High")
        self.assertEqual(insights["headline"], "The brand is receiving a significant amount of negative feedback and may require attention.")
        self.assertEqual(insights["negative_pct"], 60.0)

    def test_high_neutral_insights(self):
        summary = {
            "total_posts": 20,
            "positive_count": 3,
            "negative_count": 2,
            "neutral_count": 15,
            "positive_pct": 15.0,
            "negative_pct": 10.0,
            "neutral_pct": 75.0,
        }
        insights = generate_smart_insights(summary, brand_name="NewsNetwork")
        self.assertEqual(insights["overall_sentiment"], "Neutral")
        self.assertEqual(insights["risk_level"], "Low")
        self.assertEqual(insights["headline"], "Most discussions are informational or neutral in nature.")
        self.assertEqual(insights["neutral_pct"], 75.0)

    def test_medium_risk_insights(self):
        summary = {
            "total_posts": 20,
            "positive_count": 10,
            "negative_count": 4,
            "neutral_count": 6,
            "positive_pct": 50.0,
            "negative_pct": 20.0,
            "neutral_pct": 30.0,
        }
        insights = generate_smart_insights(summary)
        self.assertEqual(insights["risk_level"], "Medium")

    def test_empty_posts_insights(self):
        insights = generate_smart_insights({"total_posts": 0})
        self.assertEqual(insights["overall_sentiment"], "Neutral")
        self.assertEqual(insights["risk_level"], "Low")
        self.assertIn("No social media", insights["headline"])


class TestSecurityAndEnvironmentConfig(unittest.TestCase):
    """Unit tests for environment security, .env.example, and .gitignore rules."""

    def test_env_example_contents(self):
        from pathlib import Path
        env_example_path = Path(__file__).resolve().parent.parent / ".env.example"
        self.assertTrue(env_example_path.exists(), ".env.example must exist in project root.")

        content = env_example_path.read_text(encoding="utf-8")
        self.assertIn("TWITTER_BEARER_TOKEN=your_token_here", content)
        self.assertIn("APP_SECRET_KEY=your_secret_key_here", content)

    def test_gitignore_exclusions(self):
        from pathlib import Path
        gitignore_path = Path(__file__).resolve().parent.parent / ".gitignore"
        self.assertTrue(gitignore_path.exists(), ".gitignore must exist in project root.")

        content = gitignore_path.read_text(encoding="utf-8")
        self.assertIn(".env", content)
        self.assertIn("__pycache__/", content)
        self.assertIn("*.pyc", content)
        self.assertIn("brandpulse.db", content)


if __name__ == "__main__":
    unittest.main()
