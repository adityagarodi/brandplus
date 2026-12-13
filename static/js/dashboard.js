/**
 * BRANDPULSE - Dashboard Client-Side Logic
 * Uses the JavaScript Fetch API to interact asynchronously with Flask REST endpoints:
 * - GET  /api/dashboard
 * - POST /api/analyze
 *
 * Dynamically updates statistics cards, Chart.js Doughnut & Line charts,
 * recent posts table, loading states, and error handling without full page reloads.
 */

// Global Chart Instances
let sentimentDoughnutChart = null;
let sentimentTrendLineChart = null;

// ==============================================================================
// 1. Initial Page Load & UI Initialization
// ==============================================================================
document.addEventListener("DOMContentLoaded", function () {
    // Format Header Date
    const dateTextEl = document.getElementById("currentDateText");
    if (dateTextEl) {
        const now = new Date();
        const options = { weekday: "long", year: "numeric", month: "short", day: "numeric" };
        dateTextEl.textContent = now.toLocaleDateString("en-US", options);
    }

    // Mobile Sidebar Drawer Toggle
    const sidebar = document.getElementById("sidebar");
    const sidebarToggle = document.getElementById("sidebarToggle");
    const sidebarOverlay = document.getElementById("sidebarOverlay");

    if (sidebarToggle && sidebar && sidebarOverlay) {
        sidebarToggle.addEventListener("click", function () {
            sidebar.classList.toggle("open");
            sidebarOverlay.classList.toggle("active");
        });

        sidebarOverlay.addEventListener("click", function () {
            sidebar.classList.remove("open");
            sidebarOverlay.classList.remove("active");
        });
    }

    // Live Search Filter for Recent Posts Table
    const searchInput = document.getElementById("postSearchInput");
    if (searchInput) {
        searchInput.addEventListener("keyup", function () {
            const query = this.value.toLowerCase().trim();
            const rows = document.querySelectorAll("#recentPostsTable tbody tr");

            rows.forEach((row) => {
                const text = row.textContent.toLowerCase();
                row.style.display = text.includes(query) ? "" : "none";
            });
        });
    }
});

// ==============================================================================
// 2. Fetch API: Load Dashboard Data
// ==============================================================================
/**
 * Fetches dashboard statistics and active brand analysis from /api/dashboard
 * @param {number|null} searchId - Optional specific session ID to load
 */
function loadDashboardData(searchId = null) {
    showDashboardLoading(true, "Loading Dashboard...", "Fetching latest sentiment analytics from backend.");
    hideDashboardError();

    let url = "/api/dashboard";
    if (searchId) {
        url += `?search_id=${encodeURIComponent(searchId)}`;
    }

    fetch(url, {
        method: "GET",
        headers: {
            "Accept": "application/json",
        },
    })
        .then((response) => {
            if (!response.ok) {
                throw new Error(`Failed to load dashboard data (HTTP ${response.status})`);
            }
            return response.json();
        })
        .then((data) => {
            showDashboardLoading(false);

            if (data.status === "success" && (data.latest_analysis || data.analysis)) {
                const activeAnalysis = data.latest_analysis || data.analysis;
                updateDashboardDOM(activeAnalysis);
            } else {
                showDashboardEmptyState(true);
            }
        })
        .catch((error) => {
            showDashboardLoading(false);
            showDashboardError(error.message || "An unexpected error occurred while communicating with the server.");
        });
}

// ==============================================================================
// 3. Fetch API: Trigger New Brand Analysis (No Page Reload)
// ==============================================================================
/**
 * Sends asynchronous POST request to /api/analyze and updates the dashboard
 */
function triggerDynamicAnalysis() {
    const brandInput = document.getElementById("quickBrandInput");
    const countSelect = document.getElementById("quickCountSelect");
    const analyzeBtn = document.getElementById("quickAnalyzeBtn");

    const brandName = brandInput ? brandInput.value.trim() : "";
    const maxResults = countSelect ? parseInt(countSelect.value, 10) : 20;

    if (!brandName) {
        showDashboardError("Please enter a brand name to analyze.");
        return;
    }

    // Disable button & show spinner state
    if (analyzeBtn) {
        analyzeBtn.disabled = true;
        analyzeBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Analyzing...';
    }

    showDashboardLoading(
        true,
        `Analyzing sentiment for "${brandName}"...`,
        "Collecting social media posts and executing NLTK VADER polarity scoring."
    );
    hideDashboardError();

    fetch("/api/analyze", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        body: JSON.stringify({
            brand_name: brandName,
            max_results: maxResults,
        }),
    })
        .then((response) => {
            return response.json().then((json) => {
                if (!response.ok) {
                    throw new Error(json.message || `Analysis failed with status ${response.status}`);
                }
                return json;
            });
        })
        .then((data) => {
            showDashboardLoading(false);
            if (analyzeBtn) {
                analyzeBtn.disabled = false;
                analyzeBtn.innerHTML = '<i class="fa-solid fa-bolt"></i> <span>Analyze</span>';
            }

            if (data.status === "success") {
                // Reconstruct standard analysis object for DOM rendering
                const analysisObj = {
                    id: data.search_id,
                    brand_name: data.brand_name,
                    data_source: data.data_source,
                    total_posts: data.summary.total_posts,
                    positive_count: data.summary.positive_count,
                    negative_count: data.summary.negative_count,
                    neutral_count: data.summary.neutral_count,
                    positive_pct: data.summary.positive_pct,
                    negative_pct: data.summary.negative_pct,
                    neutral_pct: data.summary.neutral_pct,
                    avg_compound: data.summary.avg_compound,
                    brand_health_score: data.summary.brand_health_score,
                    created_at: new Date().toISOString().replace("T", " ").substring(0, 19),
                    posts: data.posts || [],
                };

                // Dynamically update dashboard without full reload
                updateDashboardDOM(analysisObj);

                // Update browser URL query without reloading
                if (window.history && window.history.pushState) {
                    const newUrl = `${window.location.pathname}?search_id=${data.search_id}`;
                    window.history.pushState({ searchId: data.search_id }, "", newUrl);
                }
            } else {
                showDashboardError(data.message || "Failed to analyze brand.");
            }
        })
        .catch((error) => {
            showDashboardLoading(false);
            if (analyzeBtn) {
                analyzeBtn.disabled = false;
                analyzeBtn.innerHTML = '<i class="fa-solid fa-bolt"></i> <span>Analyze</span>';
            }
            showDashboardError(error.message || "Network error while connecting to /api/analyze.");
        });
}

/**
 * Preset button helper: fills input and launches analysis
 * @param {string} brand - Brand name
 */
function quickSelectBrand(brand) {
    const input = document.getElementById("quickBrandInput");
    if (input) {
        input.value = brand;
        triggerDynamicAnalysis();
    }
}

// ==============================================================================
// 4. DOM Update Logic (Statistics, Charts & Table)
// ==============================================================================
/**
 * Renders the fetched analysis session into the DOM
 * @param {Object} analysis - The active analysis session object
 */
function updateDashboardDOM(analysis) {
    if (!analysis) {
        showDashboardEmptyState(true);
        return;
    }

    showDashboardEmptyState(false);

    // 1. Update Page Title & Banner Info
    const brandName = analysis.brand_name || "Unknown";
    const totalPosts = analysis.total_posts || (analysis.posts ? analysis.posts.length : 0);
    const posCount = analysis.positive_count || 0;
    const negCount = analysis.negative_count || 0;
    const neuCount = analysis.neutral_count || 0;

    const posPct = analysis.positive_pct !== undefined ? analysis.positive_pct : (totalPosts ? ((posCount / totalPosts) * 100).toFixed(1) : 0);
    const negPct = analysis.negative_pct !== undefined ? analysis.negative_pct : (totalPosts ? ((negCount / totalPosts) * 100).toFixed(1) : 0);
    const neuPct = analysis.neutral_pct !== undefined ? analysis.neutral_pct : (totalPosts ? ((neuCount / totalPosts) * 100).toFixed(1) : 0);

    const titleEl = document.getElementById("pageTitleHeading");
    if (titleEl) titleEl.textContent = `${brandName} Brand Dashboard`;

    const subtitleEl = document.getElementById("pageSubtitleText");
    if (subtitleEl) subtitleEl.textContent = `Monitoring real-time social media sentiment from ${analysis.data_source || "Demo Data"}`;

    const brandDisplay = document.getElementById("brandNameDisplay");
    if (brandDisplay) brandDisplay.textContent = brandName;

    const sourceDisplay = document.getElementById("brandSourceDisplay");
    if (sourceDisplay) sourceDisplay.textContent = analysis.data_source || "Demo Data";

    const dateDisplay = document.getElementById("brandDateDisplay");
    if (dateDisplay) dateDisplay.textContent = analysis.created_at || analysis.timestamp || "Just now";

    const sessionDisplay = document.getElementById("brandSessionDisplay");
    if (sessionDisplay) sessionDisplay.textContent = `#${analysis.id || "--"}`;

    const exportLink = document.getElementById("exportCsvLink");
    if (exportLink && analysis.id) {
        exportLink.href = `/api/export?session_id=${analysis.id}`;
    }

    // 2. Update 4 Statistics Cards
    const statTotal = document.getElementById("statTotalPosts");
    if (statTotal) statTotal.textContent = totalPosts;

    const statPosCount = document.getElementById("statPositiveCount");
    if (statPosCount) statPosCount.textContent = posCount;
    const statPosPct = document.getElementById("statPositivePct");
    if (statPosPct) statPosPct.textContent = `${posPct}%`;

    const statNegCount = document.getElementById("statNegativeCount");
    if (statNegCount) statNegCount.textContent = negCount;
    const statNegPct = document.getElementById("statNegativePct");
    if (statNegPct) statNegPct.textContent = `${negPct}%`;

    const statNeuCount = document.getElementById("statNeutralCount");
    if (statNeuCount) statNeuCount.textContent = neuCount;
    const statNeuPct = document.getElementById("statNeutralPct");
    if (statNeuPct) statNeuPct.textContent = `${neuPct}%`;

    // 3. Update Smart Insights Section
    renderSmartInsights(analysis, brandName);

    // 4. Update Chart.js Charts
    renderSentimentDoughnutChart(posCount, neuCount, negCount, totalPosts);
    renderSentimentTrendLineChart(analysis.posts || []);

    // 5. Update Recent Posts Table
    renderRecentPostsTable(analysis.posts || [], brandName);
}

/**
 * Renders the Smart Insights section on the dashboard
 * @param {Object} analysis - The active analysis session object
 * @param {string} brandName - Brand name
 */
function renderSmartInsights(analysis, brandName) {
    const insightsPanel = document.getElementById("insightsPanel");
    if (!insightsPanel) return;

    let insights = analysis.insights;
    if (!insights) {
        // Fallback rule-based computation if insights not directly present in object
        const total = analysis.total_posts || (analysis.posts ? analysis.posts.length : 0);
        const posCount = analysis.positive_count || 0;
        const negCount = analysis.negative_count || 0;
        const neuCount = analysis.neutral_count || 0;

        const posPct = analysis.positive_pct !== undefined ? parseFloat(analysis.positive_pct) : (total ? Number(((posCount / total) * 100).toFixed(1)) : 0);
        const negPct = analysis.negative_pct !== undefined ? parseFloat(analysis.negative_pct) : (total ? Number(((negCount / total) * 100).toFixed(1)) : 0);
        const neuPct = analysis.neutral_pct !== undefined ? parseFloat(analysis.neutral_pct) : (total ? Number(((neuCount / total) * 100).toFixed(1)) : 0);

        let overall = "Neutral";
        if (total === 0) overall = "Neutral";
        else if (posPct >= 50 || (posPct > negPct && posPct >= 40)) overall = "Positive";
        else if (negPct >= 30 || (negPct > posPct && negPct >= 25)) overall = "Negative";
        else if (neuPct >= 50 || (neuPct >= posPct && neuPct >= negPct)) overall = "Neutral";
        else if (posPct >= negPct) overall = "Positive";
        else overall = "Negative";

        let risk = "Low";
        if (negPct >= 35 || (negPct >= 25 && negPct > posPct)) risk = "High";
        else if (negPct >= 15) risk = "Medium";

        let headline = "Most discussions are informational or neutral in nature.";
        let summaryText = `Neutral commentary constitutes ${neuPct}% of audience activity for ${brandName}.`;
        if (overall === "Positive") {
            headline = "Public sentiment toward the brand is predominantly positive.";
            summaryText = `Favorable mentions represent ${posPct}% of tracked discussions for ${brandName}, reflecting strong customer satisfaction.`;
        } else if (overall === "Negative") {
            headline = "The brand is receiving a significant amount of negative feedback and may require attention.";
            summaryText = `Critical posts account for ${negPct}% of total volume for ${brandName}, indicating friction points.`;
        }

        const recs = [];
        if (risk === "High") {
            recs.push("Conduct an urgent audit of negative posts to identify recurring product or service complaints.");
            recs.push("Engage customer support teams to respond directly to public grievances.");
        } else if (risk === "Medium") {
            recs.push("Review feedback trends to prevent moderate customer concerns from escalating.");
            recs.push("Amplify positive brand initiatives and address unresolved customer inquiries.");
        } else {
            recs.push("Maintain ongoing customer engagement and amplify positive customer testimonials.");
            recs.push("Leverage strong brand perception across active marketing channels.");
        }

        insights = {
            overall_sentiment: overall,
            positive_pct: posPct,
            negative_pct: negPct,
            neutral_pct: neuPct,
            risk_level: risk,
            risk_badge_class: risk === "High" ? "badge-risk-high" : risk === "Medium" ? "badge-risk-medium" : "badge-risk-low",
            headline: headline,
            summary_text: summaryText,
            recommendations: recs
        };
    }

    // Set Headline and summary text
    const headlineEl = document.getElementById("insightHeadlineText");
    const summaryEl = document.getElementById("insightSummaryText");
    const headlineBox = document.getElementById("insightHeadlineBox");

    if (headlineEl) headlineEl.textContent = insights.headline || "Sentiment analysis completed.";
    if (summaryEl) summaryEl.textContent = insights.summary_text || "";

    if (headlineBox) {
        headlineBox.className = "insight-headline-box";
        if (insights.risk_level === "High") headlineBox.classList.add("risk-high");
        else if (insights.risk_level === "Medium") headlineBox.classList.add("risk-medium");
    }

    // Set Risk Level Badges
    const riskBadge = document.getElementById("insightRiskBadge");
    const riskVal = document.getElementById("insightRiskValue");
    const riskChipVal = document.getElementById("insightRiskChipVal");
    if (riskVal) riskVal.textContent = insights.risk_level || "Low";
    if (riskChipVal) riskChipVal.textContent = insights.risk_level || "Low";

    if (riskBadge) {
        riskBadge.className = `risk-pill ${insights.risk_badge_class || 'badge-risk-low'}`;
    }

    // Set Metrics Chips
    const overallEl = document.getElementById("insightOverallSentiment");
    const posEl = document.getElementById("insightPosPct");
    const negEl = document.getElementById("insightNegPct");
    const neuEl = document.getElementById("insightNeuPct");

    if (overallEl) overallEl.textContent = insights.overall_sentiment || "Neutral";
    if (posEl) posEl.textContent = `${insights.positive_pct || 0}%`;
    if (negEl) negEl.textContent = `${insights.negative_pct || 0}%`;
    if (neuEl) neuEl.textContent = `${insights.neutral_pct || 0}%`;

    // Set Recommendations list
    const recsList = document.getElementById("insightRecsList");
    if (recsList) {
        recsList.innerHTML = "";
        const recs = insights.recommendations || [];
        if (recs.length === 0) {
            recsList.innerHTML = "<li>Maintain regular sentiment monitoring to uphold strong reputation standards.</li>";
        } else {
            recs.forEach(r => {
                const li = document.createElement("li");
                li.textContent = r;
                recsList.appendChild(li);
            });
        }
    }
}

// ==============================================================================
// 5. Chart.js Chart Renderers
// ==============================================================================
/**
 * Renders or updates the Chart.js Doughnut chart for sentiment distribution
 */
function renderSentimentDoughnutChart(positive, neutral, negative, total) {
    const canvas = document.getElementById("sentimentDistributionChart");
    if (!canvas) return;

    const colorPos = "#16a34a"; // Green
    const colorNeu = "#d97706"; // Amber
    const colorNeg = "#dc2626"; // Red

    // Cleanly destroy previous instance to avoid canvas overlapping
    if (sentimentDoughnutChart) {
        sentimentDoughnutChart.destroy();
    }

    sentimentDoughnutChart = new Chart(canvas, {
        type: "doughnut",
        data: {
            labels: ["Positive Sentiment", "Neutral Sentiment", "Negative Sentiment"],
            datasets: [
                {
                    data: [positive, neutral, negative],
                    backgroundColor: [colorPos, colorNeu, colorNeg],
                    borderWidth: 2,
                    borderColor: "#ffffff",
                    hoverOffset: 5,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: "bottom",
                    labels: {
                        boxWidth: 12,
                        padding: 14,
                        color: "#4b5563",
                        font: {
                            family: "'Inter', sans-serif",
                            size: 12,
                            weight: "500",
                        },
                    },
                },
                tooltip: {
                    backgroundColor: "#111827",
                    padding: 10,
                    callbacks: {
                        label: function (context) {
                            const val = context.raw || 0;
                            const pct = total > 0 ? ((val / total) * 100).toFixed(1) : 0;
                            return ` ${context.label}: ${val} posts (${pct}%)`;
                        },
                    },
                },
            },
            cutout: "68%",
        },
    });
}

/**
 * Renders or updates the Chart.js Line chart showing sentiment results over time
 */
function renderSentimentTrendLineChart(posts) {
    const canvas = document.getElementById("sentimentTrendChart");
    if (!canvas) return;

    if (sentimentTrendLineChart) {
        sentimentTrendLineChart.destroy();
    }

    if (!posts || posts.length === 0) {
        return;
    }

    const colorPrimary = "#2563eb"; // Blue
    const colorPos = "#16a34a";
    const colorNeg = "#dc2626";
    const colorNeu = "#d97706";

    // Sort chronologically (oldest to newest) to display progression over time
    const sortedPosts = [...posts].sort((a, b) => {
        const dateA = new Date(a.created_at || a.created_date || 0);
        const dateB = new Date(b.created_at || b.created_date || 0);
        return dateA - dateB;
    });

    const labels = sortedPosts.map((p, idx) => {
        const dateStr = p.created_at || p.created_date;
        if (dateStr) {
            // Format to concise string e.g. "Nov 1, 10:14"
            const d = new Date(dateStr);
            if (!isNaN(d.getTime())) {
                return d.toLocaleDateString("en-US", { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
            }
        }
        return `Post #${idx + 1}`;
    });

    const compoundScores = sortedPosts.map((p) => parseFloat(p.compound_score || 0));

    const pointBackgroundColors = compoundScores.map((score) => {
        if (score >= 0.05) return colorPos;
        if (score <= -0.05) return colorNeg;
        return colorNeu;
    });

    sentimentTrendLineChart = new Chart(canvas, {
        type: "line",
        data: {
            labels: labels,
            datasets: [
                {
                    label: "VADER Polarity Score",
                    data: compoundScores,
                    borderColor: colorPrimary,
                    borderWidth: 2,
                    pointBackgroundColor: pointBackgroundColors,
                    pointBorderColor: "#ffffff",
                    pointBorderWidth: 1.5,
                    pointRadius: 4.5,
                    pointHoverRadius: 6.5,
                    tension: 0.25,
                    fill: false,
                },
            ],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false,
                },
                tooltip: {
                    backgroundColor: "#111827",
                    padding: 10,
                    callbacks: {
                        title: function (items) {
                            const idx = items[0].dataIndex;
                            const p = sortedPosts[idx];
                            return `${labels[idx]} (${p.sentiment || p.sentiment_label || "Neutral"})`;
                        },
                        label: function (context) {
                            const val = context.raw || 0;
                            return ` Polarity Score: ${val > 0 ? "+" : ""}${val.toFixed(3)}`;
                        },
                        afterLabel: function (context) {
                            const p = sortedPosts[context.dataIndex];
                            const text = p.post_text || p.text || "";
                            const snippet = text.length > 60 ? text.substring(0, 57) + "..." : text;
                            return ` Text: "${snippet}"`;
                        },
                    },
                },
            },
            scales: {
                y: {
                    min: -1.0,
                    max: 1.0,
                    ticks: {
                        stepSize: 0.5,
                        color: "#6b7280",
                        font: { family: "'JetBrains Mono', monospace", size: 11 },
                        callback: function (val) {
                            return val > 0 ? `+${val}` : `${val}`;
                        },
                    },
                    grid: {
                        color: function (context) {
                            return context.tick.value === 0 ? "#9ca3af" : "#f3f4f6";
                        },
                        lineWidth: function (context) {
                            return context.tick.value === 0 ? 1.5 : 1;
                        },
                    },
                },
                x: {
                    ticks: {
                        color: "#6b7280",
                        font: { family: "'Inter', sans-serif", size: 10.5 },
                        maxTicksLimit: 8,
                    },
                    grid: {
                        display: false,
                    },
                },
            },
        },
    });
}

// ==============================================================================
// 6. Recent Posts Table Renderer
// ==============================================================================
/**
 * Populates recent analyzed posts into the HTML table body dynamically
 */
function renderRecentPostsTable(posts, brandName) {
    const tbody = document.getElementById("recentPostsTableBody");
    if (!tbody) return;

    if (!posts || posts.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="5" class="empty-table-cell">
                    No post records found for this brand session.
                </td>
            </tr>
        `;
        return;
    }

    let rowsHtml = "";
    posts.forEach((post) => {
        const text = post.post_text || post.text || "";
        const author = post.username || post.author || "anonymous";
        const sentiment = post.sentiment || post.sentiment_label || "Neutral";
        const score = parseFloat(post.compound_score || 0.0);
        const date = post.created_at || post.created_date || "--";

        // Sentiment badge styling
        let badgeClass = "badge-neutral";
        let iconClass = "fa-minus";
        if (sentiment === "Positive") {
            badgeClass = "badge-positive";
            iconClass = "fa-check";
        } else if (sentiment === "Negative") {
            badgeClass = "badge-negative";
            iconClass = "fa-xmark";
        }

        // Score coloring
        let scoreClass = "score-neu";
        if (score >= 0.05) {
            scoreClass = "score-pos";
        } else if (score <= -0.05) {
            scoreClass = "score-neg";
        }

        const formattedScore = `${score > 0 ? "+" : ""}${score.toFixed(3)}`;

        rowsHtml += `
            <tr>
                <td class="col-post-text">
                    <div class="post-content-text">${escapeHtml(text)}</div>
                    <div class="post-author-meta">Author: ${escapeHtml(author)}</div>
                </td>
                <td class="col-brand">
                    <span class="brand-cell-tag">${escapeHtml(brandName)}</span>
                </td>
                <td class="col-sentiment">
                    <span class="badge-sentiment ${badgeClass}">
                        <i class="fa-solid ${iconClass}"></i> ${sentiment}
                    </span>
                </td>
                <td class="col-score">
                    <span class="score-value ${scoreClass}">
                        ${formattedScore}
                    </span>
                </td>
                <td class="col-date">
                    <span class="date-text">${escapeHtml(date)}</span>
                </td>
            </tr>
        `;
    });

    tbody.innerHTML = rowsHtml;
}

// ==============================================================================
// 7. Loading, Error & Empty State Helpers
// ==============================================================================
function showDashboardLoading(show, title = "Loading...", desc = "") {
    const loadingBox = document.getElementById("dashboardLoadingBox");
    const contentArea = document.getElementById("dashboardContentArea");
    const titleEl = document.getElementById("loadingTitleText");
    const descEl = document.getElementById("loadingDescText");

    if (loadingBox) {
        if (show) {
            loadingBox.classList.remove("d-none");
            if (titleEl) titleEl.textContent = title;
            if (descEl) descEl.textContent = desc;
        } else {
            loadingBox.classList.add("d-none");
        }
    }

    if (contentArea) {
        contentArea.style.opacity = show ? "0.4" : "1.0";
        contentArea.style.pointerEvents = show ? "none" : "auto";
    }
}

function showDashboardError(message) {
    const errorBox = document.getElementById("dashboardErrorBox");
    const msgEl = document.getElementById("dashboardErrorMessage");
    if (errorBox && msgEl) {
        msgEl.textContent = message;
        errorBox.classList.remove("d-none");
    }
}

function hideDashboardError() {
    const errorBox = document.getElementById("dashboardErrorBox");
    if (errorBox) {
        errorBox.classList.add("d-none");
    }
}

function showDashboardEmptyState(show) {
    const emptyState = document.getElementById("dashboardEmptyState");
    const contentArea = document.getElementById("dashboardContentArea");

    if (emptyState) {
        if (show) {
            emptyState.classList.remove("d-none");
        } else {
            emptyState.classList.add("d-none");
        }
    }

    if (contentArea) {
        if (show) {
            contentArea.classList.add("d-none");
        } else {
            contentArea.classList.remove("d-none");
        }
    }
}

/**
 * Utility helper to prevent XSS in dynamic table text insertion
 */
function escapeHtml(str) {
    if (!str) return "";
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}
