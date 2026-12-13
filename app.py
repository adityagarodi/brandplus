"""
BRANDPULSE - Flask Web Backend & API Controller
Provides routes for dashboard rendering, brand sentiment monitoring,
REST API endpoints, SQLite history archival, and CSV reporting.
"""

import io
import csv
from datetime import datetime
from typing import Optional
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, Response
from config.config import Config
from database.database import (
    init_db,
    save_analysis,
    get_recent_searches,
    get_analysis_history,
    get_search_by_id,
    get_posts_by_session,
    get_global_stats,
    delete_search,
)
from services.social_media_service import fetch_brand_posts, SocialMediaService
from services.sentiment_service import analyze_sentiment, analyze_posts, SentimentService

app = Flask(__name__)
app.config["SECRET_KEY"] = Config.SECRET_KEY

# Initialize database schema on startup
with app.app_context():
    init_db()


# ==============================================================================
# HTML Template Page Routes
# ==============================================================================

@app.route("/", methods=["GET"])
def dashboard():
    """
    GET /
    Displays the primary BRANDPULSE dashboard.
    Loads global statistics, recent search summaries, and visualizes
    the most recent brand analysis session.
    """
    global_stats = get_global_stats()
    recent_searches = get_recent_searches(limit=10)

    # Optional: view specific analysis via ?search_id= parameter
    requested_id = request.args.get("search_id", type=int)
    active_analysis = None

    if requested_id:
        active_analysis = get_search_by_id(requested_id)
    elif recent_searches:
        active_analysis = get_search_by_id(recent_searches[0]["id"])
    else:
        # Pre-seed initial sample analysis if database is completely empty
        posts = fetch_brand_posts("Apple", max_results=10)
        if posts:
            res = analyze_posts(posts)
            source = posts[0].get("source", "Demo Data")
            search_id = save_analysis("Apple", res["summary"], res["analyzed_posts"], source)
            active_analysis = get_search_by_id(search_id)
            recent_searches = get_recent_searches(limit=10)
            global_stats = get_global_stats()

    return render_template(
        "dashboard.html",
        analysis=active_analysis,
        recent_searches=recent_searches,
        global_stats=global_stats,
        twitter_configured=Config.is_twitter_configured(),
    )


@app.route("/report/<int:search_id>", methods=["GET"])
def view_report(search_id: int):
    """
    GET /report/<search_id>
    Direct shortcut to view a specific historical analysis dashboard.
    """
    return redirect(url_for("dashboard", search_id=search_id))


@app.route("/analyze", methods=["GET", "POST"])
def analyze():
    """
    GET /analyze
    Displays the brand analysis and single-text sentiment tester page.
    Also handles web form submissions from browsers.
    """
    single_result = None

    if request.method == "POST":
        action_type = request.form.get("action_type", "brand")

        # 1. Instant Single Text / Tweet evaluation
        if action_type == "single_text":
            custom_text = request.form.get("custom_text", "").strip()
            if not custom_text:
                flash("Please enter some text to analyze.", "warning")
            else:
                single_result = analyze_sentiment(custom_text)

        # 2. Multi-post Brand Monitoring via Web Form
        else:
            brand_name = request.form.get("brand_name", "").strip()
            post_count = int(request.form.get("post_count", 20))

            if not brand_name:
                flash("Please provide a brand name or keyword.", "warning")
                return render_template("analyze.html", single_result=single_result)

            # Step 1: Collect posts
            posts = fetch_brand_posts(brand_name, max_results=post_count)

            if not posts:
                flash(f"No social media posts found for '{brand_name}'.", "danger")
                return render_template("analyze.html", single_result=single_result)

            # Step 2: NLP Sentiment Analysis
            analysis_result = analyze_posts(posts)
            source_label = posts[0].get("source", "Demo Data")

            # Step 3: Save to SQLite
            search_id = save_analysis(
                brand_name=brand_name,
                summary=analysis_result["summary"],
                posts=analysis_result["analyzed_posts"],
                data_source=source_label,
            )

            flash(f"Successfully analyzed {len(posts)} posts for '{brand_name}' using {source_label}!", "success")
            return redirect(url_for("dashboard", search_id=search_id))

    return render_template(
        "analyze.html",
        single_result=single_result,
        twitter_configured=Config.is_twitter_configured(),
    )


@app.route("/history", methods=["GET"])
def history():
    """
    GET /history
    Displays the table of previous brand sentiment audits stored in SQLite.
    Supports search by brand name and sorting by newest analysis.
    """
    search_query = request.args.get("search", "").strip()
    sort_order = request.args.get("sort", "newest").strip()

    searches = get_analysis_history(limit=500, search=search_query or None, sort_by=sort_order)
    global_stats = get_global_stats()
    return render_template(
        "history.html",
        searches=searches,
        global_stats=global_stats,
        current_search=search_query,
        current_sort=sort_order,
    )


@app.route("/delete/<int:search_id>", methods=["POST"])
def delete_record(search_id: int):
    """
    POST /delete/<search_id>
    Deletes an analysis session and its associated posts from the database.
    """
    delete_search(search_id)
    flash("Analysis record successfully removed from history.", "info")
    return redirect(url_for("history"))


# ==============================================================================
# REST API Endpoints (JSON & CSV)
# ==============================================================================

@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    """
    POST /api/analyze
    Accepts JSON payload:
    {
        "brand_name": "example",
        "max_results": 20
    }

    Process:
    1. Fetch posts using social_media_service.
    2. Analyze each post using sentiment_service.
    3. Save results to SQLite database.
    4. Return JSON response with summary and analyzed posts.
    """
    payload = request.get_json(silent=True)

    if not payload or not isinstance(payload, dict):
        return jsonify({
            "status": "error",
            "message": "Invalid request. JSON body required with 'brand_name'."
        }), 400

    brand_name = payload.get("brand_name", "").strip()
    if not brand_name:
        return jsonify({
            "status": "error",
            "message": "Parameter 'brand_name' is required and cannot be empty."
        }), 400

    try:
        max_results = int(payload.get("max_results", 20))
        max_results = min(max(max_results, 1), 100)
    except (ValueError, TypeError):
        max_results = 20

    # Step 1: Fetch posts
    posts = fetch_brand_posts(brand_name, max_results=max_results)
    if not posts:
        return jsonify({
            "status": "error",
            "message": f"No posts could be retrieved for '{brand_name}'."
        }), 404

    # Step 2: Analyze sentiment of each post
    analysis_result = analyze_posts(posts)
    data_source = posts[0].get("source", "Demo Data")

    # Step 3: Save results to SQLite
    search_id = save_analysis(
        brand_name=brand_name,
        summary=analysis_result["summary"],
        posts=analysis_result["analyzed_posts"],
        data_source=data_source,
    )

    # Step 4: Return JSON results
    insights = analysis_result.get("insights") or analysis_result["summary"].get("insights")
    keywords = analysis_result.get("keywords") or analysis_result["summary"].get("keywords")

    return jsonify({
        "status": "success",
        "search_id": search_id,
        "brand_name": brand_name,
        "data_source": data_source,
        "summary": analysis_result["summary"],
        "insights": insights,
        "keywords": keywords,
        "posts": analysis_result["analyzed_posts"],
    }), 201


@app.route("/api/single-sentiment", methods=["POST"])
def api_single_sentiment():
    """
    POST /api/single-sentiment
    Quick JSON endpoint for scoring a single text string.
    """
    payload = request.get_json(silent=True) or {}
    text = payload.get("text", "").strip()
    if not text:
        return jsonify({"status": "error", "message": "Text is required."}), 400

    result = analyze_sentiment(text)
    return jsonify({"status": "success", "result": result}), 200


@app.route("/api/dashboard", methods=["GET"])
def api_dashboard():
    """
    GET /api/dashboard
    Returns dashboard statistics, platform metrics, and the active analysis session in JSON.
    Supports optional query parameter ?search_id=N.
    """
    search_id = request.args.get("search_id", type=int)
    global_stats = get_global_stats()
    recent = get_recent_searches(limit=10)

    if search_id:
        active_analysis = get_search_by_id(search_id)
    elif recent:
        active_analysis = get_search_by_id(recent[0]["id"])
    else:
        active_analysis = None

    return jsonify({
        "status": "success",
        "global_statistics": global_stats,
        "recent_searches": recent,
        "latest_analysis": active_analysis,
        "analysis": active_analysis,
    }), 200


@app.route("/api/history", methods=["GET"])
def api_history():
    """
    GET /api/history
    Returns saved analysis history records in JSON format.
    Supports optional query parameters: ?limit=N, ?page=N, ?search=name, ?sort=newest|oldest|brand|posts.
    """
    limit = request.args.get("limit", default=50, type=int)
    limit = min(max(limit, 1), 500)
    page = request.args.get("page", default=1, type=int)
    page = max(page, 1)
    search_query = request.args.get("search", "").strip()
    sort_order = request.args.get("sort", "newest").strip()

    all_records = get_analysis_history(limit=1000, search=search_query or None, sort_by=sort_order)
    total_count = len(all_records)

    start_idx = (page - 1) * limit
    end_idx = start_idx + limit
    paginated_data = all_records[start_idx:end_idx]

    return jsonify({
        "status": "success",
        "total": total_count,
        "count": len(paginated_data),
        "page": page,
        "limit": limit,
        "total_pages": (total_count + limit - 1) // limit if total_count > 0 else 1,
        "data": paginated_data,
    }), 200


@app.route("/api/session/<int:session_id>", methods=["GET"])
@app.route("/api/history/<int:session_id>", methods=["GET"])
def api_session_details(session_id: int):
    """
    GET /api/session/<session_id> or GET /api/history/<session_id>
    Returns detailed analysis session data including all child analyzed posts.
    """
    session_data = get_search_by_id(session_id)
    if not session_data:
        return jsonify({
            "status": "error",
            "message": f"Analysis session #{session_id} not found."
        }), 404

    return jsonify({
        "status": "success",
        "session": session_data,
        "data": session_data
    }), 200


@app.route("/api/export", methods=["GET"])
@app.route("/export", methods=["GET"])
@app.route("/api/export/<int:session_id>", methods=["GET"])
@app.route("/export/<int:session_id>", methods=["GET"])
def export_csv(session_id: Optional[int] = None):
    """
    GET /api/export?session_id=ID
    Exports analyzed brand social posts as a downloadable CSV file.
    Columns:
    - Brand Name
    - Post Text
    - Username
    - Platform
    - Sentiment
    - Compound Score
    - Analysis Date
    """
    # 1. Resolve session_id from query parameter ?session_id= or ?search_id= or path parameter
    target_id = session_id or request.args.get("session_id", type=int) or request.args.get("search_id", type=int)

    analysis = None
    if target_id:
        analysis = get_search_by_id(target_id)
    else:
        # Fallback to the most recent analysis session if none specified
        recent = get_recent_searches(limit=1)
        if recent:
            analysis = get_search_by_id(recent[0]["id"])

    # 2. Handle cases where no data exists
    if not analysis or not analysis.get("posts"):
        if request.path.startswith("/api/"):
            return jsonify({
                "status": "error",
                "message": f"No analysis records found to export{f' for session #{target_id}' if target_id else ''}."
            }), 404
        flash("No analysis records available to export.", "warning")
        return redirect(url_for("history"))

    # 3. Dynamically generate the CSV in memory using Python's csv module
    output = io.StringIO()
    writer = csv.writer(output)

    # Required Columns:
    writer.writerow([
        "Brand Name",
        "Post Text",
        "Username",
        "Platform",
        "Sentiment",
        "Compound Score",
        "Analysis Date"
    ])

    brand_name = analysis.get("brand_name", "Brand")
    posts = analysis.get("posts", [])

    for post in posts:
        post_text = post.get("post_text") or post.get("text", "")
        username = post.get("username") or post.get("author", "anonymous")
        platform = post.get("source") or post.get("platform", "Demo Data")
        sentiment = post.get("sentiment") or post.get("sentiment_label", "Neutral")
        compound_score = post.get("compound_score", 0.0)
        analysis_date = post.get("created_at") or post.get("created_date") or analysis.get("created_at", "")

        writer.writerow([
            brand_name,
            post_text,
            username,
            platform,
            sentiment,
            compound_score,
            analysis_date
        ])

    csv_data = output.getvalue()

    # 4. Generate meaningful file name: brandpulse_brandname_date.csv
    clean_brand = "".join(c for c in brand_name.lower().replace(" ", "_") if c.isalnum() or c == "_")
    date_stamp = datetime.now().strftime("%Y%m%d")
    filename = f"brandpulse_{clean_brand}_{date_stamp}.csv"

    return Response(
        csv_data,
        mimetype="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
            "Content-Type": "text/csv; charset=utf-8"
        }
    )


# Alias for backwards compatibility with any template routes
api_export = export_csv


# ==============================================================================
# Error Handlers
# ==============================================================================

@app.errorhandler(404)
def not_found_error(error):
    if request.path.startswith("/api/"):
        return jsonify({"status": "error", "message": "Resource not found."}), 404
    flash("The requested page was not found.", "warning")
    return redirect(url_for("dashboard"))


@app.errorhandler(500)
def internal_error(error):
    if request.path.startswith("/api/"):
        return jsonify({"status": "error", "message": "Internal server error occurred."}), 500
    flash("An unexpected server error occurred.", "danger")
    return redirect(url_for("dashboard"))


# ==============================================================================
# Main Entry Point
# ==============================================================================

if __name__ == "__main__":
    print("=" * 65)
    print("  BRANDPULSE - Social Media Sentiment Analysis Dashboard")
    print("  Running locally on http://127.0.0.1:5000")
    print("=" * 65)
    app.run(host="0.0.0.0", port=5000, debug=Config.DEBUG)
