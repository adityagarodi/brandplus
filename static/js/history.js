/**
 * BRANDPULSE - Analysis History Module
 * Handles client-side search by brand name, sorting by newest analysis,
 * pagination controls, and the "View Details" modal with full post sentiment inspection.
 */

document.addEventListener("DOMContentLoaded", function () {
    // -------------------------------------------------------------------------
    // 1. DOM Elements
    // -------------------------------------------------------------------------
    const brandSearchInput = document.getElementById("brandSearchInput");
    const clearSearchBtn = document.getElementById("clearSearchBtn");
    const historySortSelect = document.getElementById("historySortSelect");
    const pageSizeSelect = document.getElementById("pageSizeSelect");
    const historyTableBody = document.getElementById("historyTableBody");
    const paginationInfo = document.getElementById("paginationInfo");
    const paginationSummary = document.getElementById("paginationSummary");
    const paginationButtons = document.getElementById("paginationButtons");
    const prevPageBtn = document.getElementById("prevPageBtn");
    const nextPageBtn = document.getElementById("nextPageBtn");
    const pageNumbersContainer = document.getElementById("pageNumbers");
    const noResultsRow = document.getElementById("noResultsRow");

    // Modal Elements
    const detailsModal = document.getElementById("detailsModal");
    const closeModalBtn = document.getElementById("closeModalBtn");
    const modalCloseActionBtn = document.getElementById("modalCloseActionBtn");
    const modalBrandName = document.getElementById("modalBrandName");
    const modalSessionId = document.getElementById("modalSessionId");
    const modalDate = document.getElementById("modalDate");
    const modalSource = document.getElementById("modalSource");
    const modalTotalPosts = document.getElementById("modalTotalPosts");
    const modalPosCount = document.getElementById("modalPosCount");
    const modalPosPct = document.getElementById("modalPosPct");
    const modalNegCount = document.getElementById("modalNegCount");
    const modalNegPct = document.getElementById("modalNegPct");
    const modalNeuCount = document.getElementById("modalNeuCount");
    const modalNeuPct = document.getElementById("modalNeuPct");
    const modalHealthScore = document.getElementById("modalHealthScore");
    const modalPostsTableBody = document.getElementById("modalPostsTableBody");
    const modalDashboardLink = document.getElementById("modalDashboardLink");
    const modalExportLink = document.getElementById("modalExportLink");
    const modalLoadingSpinner = document.getElementById("modalLoadingSpinner");
    const modalDataContent = document.getElementById("modalDataContent");

    // Exit if not on history page
    if (!historyTableBody) return;

    // -------------------------------------------------------------------------
    // 2. Data State Initialization
    // -------------------------------------------------------------------------
    // Ingest initial sessions data from embedded JSON if available, or parse from table rows
    let rawSessions = [];
    const embeddedDataElement = document.getElementById("initialHistoryData");
    if (embeddedDataElement && embeddedDataElement.textContent.trim()) {
        try {
            rawSessions = JSON.parse(embeddedDataElement.textContent);
        } catch (e) {
            console.error("Failed to parse initial embedded history data:", e);
        }
    }

    // State object
    const state = {
        searchQuery: "",
        sortBy: "newest", // default: Sort by newest analysis
        currentPage: 1,
        pageSize: 10,
        filteredRecords: [...rawSessions]
    };

    // -------------------------------------------------------------------------
    // 3. Search and Filtering Logic
    // -------------------------------------------------------------------------
    function applyFilterAndSort() {
        const query = state.searchQuery.trim().toLowerCase();

        // 1. Filter by brand name
        let records = rawSessions.filter(session => {
            const brand = (session.brand_name || "").toLowerCase();
            return !query || brand.includes(query);
        });

        // 2. Sort by selected criterion (default: newest analysis)
        records.sort((a, b) => {
            if (state.sortBy === "oldest") {
                return (a.id || 0) - (b.id || 0);
            } else if (state.sortBy === "brand_asc") {
                return (a.brand_name || "").localeCompare(b.brand_name || "");
            } else if (state.sortBy === "brand_desc") {
                return (b.brand_name || "").localeCompare(a.brand_name || "");
            } else if (state.sortBy === "posts_desc") {
                return (b.total_posts || 0) - (a.total_posts || 0);
            } else if (state.sortBy === "posts_asc") {
                return (a.total_posts || 0) - (b.total_posts || 0);
            } else {
                // "newest" by ID or timestamp desc
                return (b.id || 0) - (a.id || 0);
            }
        });

        state.filteredRecords = records;
        state.currentPage = 1; // Reset to page 1 on filter or sort change
        renderTable();
    }

    // -------------------------------------------------------------------------
    // 4. Table and Pagination Rendering
    // -------------------------------------------------------------------------
    function renderTable() {
        const totalRecords = state.filteredRecords.length;
        const totalPages = Math.ceil(totalRecords / state.pageSize) || 1;

        if (state.currentPage > totalPages) {
            state.currentPage = totalPages;
        }

        const startIndex = (state.currentPage - 1) * state.pageSize;
        const endIndex = Math.min(startIndex + state.pageSize, totalRecords);
        const pageRecords = state.filteredRecords.slice(startIndex, endIndex);

        // Update records counter
        if (totalRecords === 0) {
            paginationInfo.textContent = "Showing 0 records";
            paginationSummary.textContent = "Page 0 of 0";
        } else {
            paginationInfo.textContent = `Showing ${startIndex + 1} to ${endIndex} of ${totalRecords} sessions`;
            paginationSummary.textContent = `Page ${state.currentPage} of ${totalPages}`;
        }

        // Render table body rows
        historyTableBody.innerHTML = "";

        if (pageRecords.length === 0) {
            const noResultsTr = document.createElement("tr");
            noResultsTr.innerHTML = `
                <td colspan="7" class="empty-table-cell">
                    <div class="empty-filter-state">
                        <i class="fa-solid fa-magnifying-glass empty-filter-icon"></i>
                        <p class="empty-filter-title">No brand analysis found matching "${escapeHtml(state.searchQuery)}"</p>
                        <p class="empty-filter-sub">Try searching with a different brand keyword or clear the search filter.</p>
                        <button type="button" class="btn-clear-filter" id="resetFilterBtn">Clear Search</button>
                    </div>
                </td>
            `;
            historyTableBody.appendChild(noResultsTr);

            const resetFilterBtn = document.getElementById("resetFilterBtn");
            if (resetFilterBtn) {
                resetFilterBtn.addEventListener("click", () => {
                    brandSearchInput.value = "";
                    state.searchQuery = "";
                    clearSearchBtn.classList.add("is-hidden");
                    applyFilterAndSort();
                });
            }
        } else {
            pageRecords.forEach(item => {
                const tr = document.createElement("tr");
                tr.setAttribute("data-session-id", item.id);

                const brandInitial = (item.brand_name && item.brand_name.length > 0)
                    ? item.brand_name.charAt(0).toUpperCase()
                    : "B";

                tr.innerHTML = `
                    <td>
                        <div class="brand-cell">
                            <span class="brand-avatar">${brandInitial}</span>
                            <div class="brand-info">
                                <span class="brand-title">${escapeHtml(item.brand_name || "Unknown")}</span>
                                <span class="brand-session-tag">Session #${item.id}</span>
                            </div>
                        </div>
                    </td>
                    <td class="text-center">
                        <span class="posts-count-tag">${item.total_posts || 0}</span>
                    </td>
                    <td class="text-center">
                        <span class="sentiment-pill pill-pos" title="${item.positive_count || 0} positive posts">
                            <i class="fa-solid fa-arrow-trend-up"></i>
                            <span class="pill-number">${item.positive_count || 0}</span>
                            <span class="pill-pct">(${item.positive_pct || 0}%)</span>
                        </span>
                    </td>
                    <td class="text-center">
                        <span class="sentiment-pill pill-neg" title="${item.negative_count || 0} negative posts">
                            <i class="fa-solid fa-arrow-trend-down"></i>
                            <span class="pill-number">${item.negative_count || 0}</span>
                            <span class="pill-pct">(${item.negative_pct || 0}%)</span>
                        </span>
                    </td>
                    <td class="text-center">
                        <span class="sentiment-pill pill-neu" title="${item.neutral_count || 0} neutral posts">
                            <i class="fa-solid fa-minus"></i>
                            <span class="pill-number">${item.neutral_count || 0}</span>
                            <span class="pill-pct">(${item.neutral_pct || 0}%)</span>
                        </span>
                    </td>
                    <td>
                        <span class="date-cell">
                            <i class="fa-regular fa-calendar-days date-icon"></i>
                            <span>${escapeHtml(item.created_at || item.timestamp || "Recently")}</span>
                        </span>
                    </td>
                    <td class="text-right">
                        <div class="action-btn-group">
                            <button type="button" class="btn-action-view" data-session-id="${item.id}" title="View session details and posts">
                                <i class="fa-solid fa-eye"></i> View Details
                            </button>
                            <a href="/api/export?session_id=${item.id}" class="btn-action-export" title="Export CSV for ${escapeHtml(item.brand_name || 'Brand')}">
                                <i class="fa-solid fa-download"></i> Export CSV
                            </a>
                        </div>
                    </td>
                `;
                historyTableBody.appendChild(tr);
            });
        }

        // Render pagination controls
        renderPaginationButtons(totalPages);

        // Bind View Details buttons
        document.querySelectorAll(".btn-action-view").forEach(btn => {
            btn.addEventListener("click", function () {
                const sessionId = this.getAttribute("data-session-id");
                openSessionModal(sessionId);
            });
        });
    }

    // -------------------------------------------------------------------------
    // 5. Pagination Buttons Builder
    // -------------------------------------------------------------------------
    function renderPaginationButtons(totalPages) {
        prevPageBtn.disabled = state.currentPage <= 1;
        nextPageBtn.disabled = state.currentPage >= totalPages;

        pageNumbersContainer.innerHTML = "";

        if (totalPages <= 1) return;

        // Build numeric pagination window (e.g. max 5 buttons)
        const maxVisible = 5;
        let startPage = Math.max(1, state.currentPage - Math.floor(maxVisible / 2));
        let endPage = Math.min(totalPages, startPage + maxVisible - 1);

        if (endPage - startPage + 1 < maxVisible) {
            startPage = Math.max(1, endPage - maxVisible + 1);
        }

        for (let i = startPage; i <= endPage; i++) {
            const pageBtn = document.createElement("button");
            pageBtn.type = "button";
            pageBtn.className = `page-num-btn ${i === state.currentPage ? "active" : ""}`;
            pageBtn.textContent = i;
            pageBtn.addEventListener("click", () => {
                state.currentPage = i;
                renderTable();
            });
            pageNumbersContainer.appendChild(pageBtn);
        }
    }

    // -------------------------------------------------------------------------
    // 6. View Details Modal Handler
    // -------------------------------------------------------------------------
    function openSessionModal(sessionId) {
        if (!detailsModal) return;

        // Reset and display modal with loading state
        detailsModal.classList.remove("is-hidden");
        document.body.classList.add("modal-open");
        modalLoadingSpinner.classList.remove("is-hidden");
        modalDataContent.classList.add("is-hidden");

        modalBrandName.textContent = "Loading Analysis...";
        modalSessionId.textContent = `Session #${sessionId}`;

        // Fetch detailed session information and posts from backend
        fetch(`/api/session/${sessionId}`)
            .then(res => {
                if (!res.ok) throw new Error(`HTTP error ${res.status}`);
                return res.json();
            })
            .then(data => {
                if (data.status === "success" && data.session) {
                    populateModal(data.session);
                } else {
                    throw new Error(data.message || "Could not retrieve session");
                }
            })
            .catch(err => {
                console.error("Error fetching session details:", err);
                modalLoadingSpinner.classList.add("is-hidden");
                modalDataContent.classList.remove("is-hidden");
                modalBrandName.textContent = "Error Loading Session";
                modalPostsTableBody.innerHTML = `
                    <tr>
                        <td colspan="4" class="empty-table-cell text-neg">
                            Failed to load session details. Please try again.
                        </td>
                    </tr>
                `;
            });
    }

    function populateModal(session) {
        modalBrandName.textContent = session.brand_name || "Brand Analysis";
        modalSessionId.textContent = `Session #${session.id}`;
        modalDate.textContent = session.created_at || session.timestamp || "N/A";
        modalSource.textContent = session.data_source || "Demo Data";

        const total = session.total_posts || 0;
        const pos = session.positive_count || 0;
        const neg = session.negative_count || 0;
        const neu = session.neutral_count || 0;

        const posPct = session.positive_pct !== undefined ? session.positive_pct : (total > 0 ? ((pos / total) * 100).toFixed(1) : 0);
        const negPct = session.negative_pct !== undefined ? session.negative_pct : (total > 0 ? ((neg / total) * 100).toFixed(1) : 0);
        const neuPct = session.neutral_pct !== undefined ? session.neutral_pct : (total > 0 ? ((neu / total) * 100).toFixed(1) : 0);

        modalTotalPosts.textContent = total;
        modalPosCount.textContent = pos;
        modalPosPct.textContent = `${posPct}%`;
        modalNegCount.textContent = neg;
        modalNegPct.textContent = `${negPct}%`;
        modalNeuCount.textContent = neu;
        modalNeuPct.textContent = `${neuPct}%`;

        if (modalHealthScore) {
            modalHealthScore.textContent = `${session.brand_health_score || 50}/100`;
        }

        // Populate Smart Insights Callout
        const insightBox = document.getElementById("modalInsightBox");
        const insightHeadline = document.getElementById("modalInsightHeadline");
        const insightSummary = document.getElementById("modalInsightSummary");
        const insights = session.insights || (function() {
            let overall = posPct >= 50 ? "Positive" : (negPct >= 30 ? "Negative" : "Neutral");
            let headline = overall === "Positive"
                ? "Public sentiment toward the brand is predominantly positive."
                : (overall === "Negative"
                    ? "The brand is receiving a significant amount of negative feedback and may require attention."
                    : "Most discussions are informational or neutral in nature.");
            let risk = negPct >= 35 ? "High" : (negPct >= 15 ? "Medium" : "Low");
            return { headline: headline, summary_text: `Analysis indicates ${overall.toLowerCase()} sentiment with ${risk.toLowerCase()} reputation risk.`, risk_level: risk };
        })();

        if (insightHeadline) insightHeadline.textContent = insights.headline;
        if (insightSummary) insightSummary.textContent = insights.summary_text;
        if (insightBox) {
            insightBox.className = "insight-headline-box";
            if (insights.risk_level === "High") insightBox.classList.add("risk-high");
            else if (insights.risk_level === "Medium") insightBox.classList.add("risk-medium");
        }

        // Set action button links
        modalDashboardLink.href = `/report/${session.id}`;
        modalExportLink.href = `/api/export?session_id=${session.id}`;

        // Populate posts table
        modalPostsTableBody.innerHTML = "";
        const posts = session.posts || [];

        if (posts.length === 0) {
            modalPostsTableBody.innerHTML = `
                <tr>
                    <td colspan="4" class="empty-table-cell">
                        No individual posts found for this session.
                    </td>
                </tr>
            `;
        } else {
            posts.forEach(p => {
                const tr = document.createElement("tr");

                const sentiment = p.sentiment || p.sentiment_label || "Neutral";
                let badgeClass = "badge-neutral";
                if (sentiment === "Positive") badgeClass = "badge-positive";
                if (sentiment === "Negative") badgeClass = "badge-negative";

                const score = p.compound_score !== undefined ? Number(p.compound_score).toFixed(2) : "0.00";
                const author = p.username || p.author || "user";
                const text = p.post_text || p.text || "";

                tr.innerHTML = `
                    <td class="col-post-text">
                        <div class="modal-post-text">${escapeHtml(text)}</div>
                    </td>
                    <td><span class="author-tag">@${escapeHtml(author.replace(/^@/, ''))}</span></td>
                    <td><span class="sentiment-badge ${badgeClass}">${sentiment}</span></td>
                    <td class="text-right"><span class="score-tag">${score}</span></td>
                `;
                modalPostsTableBody.appendChild(tr);
            });
        }

        // Reveal content
        modalLoadingSpinner.classList.add("is-hidden");
        modalDataContent.classList.remove("is-hidden");
    }

    function closeModal() {
        if (!detailsModal) return;
        detailsModal.classList.add("is-hidden");
        document.body.classList.remove("modal-open");
    }

    // -------------------------------------------------------------------------
    // 7. Event Listeners
    // -------------------------------------------------------------------------
    // Search input
    brandSearchInput.addEventListener("input", function () {
        state.searchQuery = this.value;
        if (this.value.trim().length > 0) {
            clearSearchBtn.classList.remove("is-hidden");
        } else {
            clearSearchBtn.classList.add("is-hidden");
        }
        applyFilterAndSort();
    });

    // Clear search button
    clearSearchBtn.addEventListener("click", function () {
        brandSearchInput.value = "";
        state.searchQuery = "";
        clearSearchBtn.classList.add("is-hidden");
        brandSearchInput.focus();
        applyFilterAndSort();
    });

    // Sort selector (Sort by newest analysis default)
    historySortSelect.addEventListener("change", function () {
        state.sortBy = this.value;
        applyFilterAndSort();
    });

    // Page size dropdown
    pageSizeSelect.addEventListener("change", function () {
        state.pageSize = parseInt(this.value, 10) || 10;
        state.currentPage = 1;
        renderTable();
    });

    // Prev / Next buttons
    prevPageBtn.addEventListener("click", function () {
        if (state.currentPage > 1) {
            state.currentPage--;
            renderTable();
        }
    });

    nextPageBtn.addEventListener("click", function () {
        const totalPages = Math.ceil(state.filteredRecords.length / state.pageSize) || 1;
        if (state.currentPage < totalPages) {
            state.currentPage++;
            renderTable();
        }
    });

    // Modal Close events
    if (closeModalBtn) closeModalBtn.addEventListener("click", closeModal);
    if (modalCloseActionBtn) modalCloseActionBtn.addEventListener("click", closeModal);

    // Close on backdrop click
    if (detailsModal) {
        detailsModal.addEventListener("click", function (e) {
            if (e.target === detailsModal) closeModal();
        });
    }

    // Close on Escape key
    document.addEventListener("keydown", function (e) {
        if (e.key === "Escape" && detailsModal && !detailsModal.classList.contains("is-hidden")) {
            closeModal();
        }
    });

    // -------------------------------------------------------------------------
    // 8. Utility Functions
    // -------------------------------------------------------------------------
    function escapeHtml(text) {
        if (!text) return "";
        return text
            .toString()
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }

    // -------------------------------------------------------------------------
    // 9. Initial Render
    // -------------------------------------------------------------------------
    applyFilterAndSort();
});

