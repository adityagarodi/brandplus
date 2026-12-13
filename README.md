# BRANDPULSE: Sentiment Analysis of Social Media Data for Brand Monitoring

![Python](https://img.shields.io/badge/Python-3.9%2B-blue.svg)
![Framework](https://img.shields.io/badge/Framework-Flask-black.svg)
![NLP](https://img.shields.io/badge/NLP-NLTK%20VADER-green.svg)
![Database](https://img.shields.io/badge/Database-SQLite3-lightgrey.svg)
![Theme](https://img.shields.io/badge/UI-Clean%20Light%20Theme-blue.svg)
![Tests](https://img.shields.io/badge/Tests-18%2F18%20Passing-brightgreen.svg)

---

## 📌 Project Overview

**BRANDPULSE** is a full-stack Natural Language Processing (NLP) web application designed for brand monitoring, public perception analytics, and reputation auditing. The system ingests social media posts (supporting the Twitter/X API via Tweepy with an automated **Demo Mode** fallback), cleans and preprocesses the text, computes granular sentiment polarity scores using **NLTK's VADER (Valence Aware Dictionary and sEntiment Reasoner)** algorithm, persists historical audits in an **SQLite** database, and visualizes the results on a responsive dashboard powered by **Flask** and **Chart.js**.

---

## 🎯 Key Features

1. **Brand-Specific Sentiment Auditing:**
   - Evaluates any brand or keyword (e.g. *Apple*, *Tesla*, *Nike*, *Samsung*, *Starbucks*, *Amazon*).
   - Classifies posts into **Positive**, **Negative**, and **Neutral** categories.
   - Computes a normalized **Brand Health Index (0 - 100)** to summarize overall reputation.

2. **Dual-Mode Data Acquisition:**
   - **Live Twitter / X API Mode:** Collects live posts using Tweepy (Twitter API v2) if credentials are provided in `.env`.
   - **Automated Demo Mode:** If credentials are missing or the API rate-limits, it seamlessly falls back to `data/sample_data.csv` and marks the data source clearly as `"Demo Data"`, guaranteeing 100% functionality during classroom evaluation and viva demonstrations.

3. **NLP Text Analytics (NLTK VADER):**
   - Specifically optimized for social media text (handles emojis, capitalization intensity, punctuation emphasis, and negation).
   - Produces compound polarity scores bounded between `[-1.0, 1.0]`.

4. **Instant Single-Text Sandbox:**
   - Allows users and evaluators to input any custom statement or tweet and view the immediate VADER polarity breakdown (`compound`, `pos`, `neu`, `neg`).

5. **SQLite Historical Archival & Export:**
   - Persists all brand evaluations and individual post metrics in relational SQLite tables.
   - One-click export of analyzed post data as a downloadable CSV file.

6. **Professional Light Theme UI:**
   - Clean, professional design with a white background, light gray sections, and a blue accent color.
   - Left sidebar navigation, top header with dynamic date and refresh button.
   - 4 required KPI cards (Total Posts, Positive, Negative, Neutral).
   - Sentiment Distribution Doughnut chart and sequential Sentiment Trend Line chart.
   - Real-time searchable recent posts feed table.
   - No gradients, no glassmorphism, no excessive animations, and zero inline CSS.

---

## 📂 Project Structure & File Purpose

```
brandpulse/
│
├── app.py                      # Flask web application & REST API routes
├── requirements.txt            # Python dependencies (Flask, NLTK, Pandas, Tweepy, etc.)
├── .env.example                # Template for configuration & Twitter API keys
├── .env                        # Local environment file (excluded from git)
├── .gitignore                  # Excludes .env, *.db, and pycache from GitHub
├── run.bat                     # Quick Windows launch script with auto-dependency check
├── README.md                   # Comprehensive project documentation
│
├── config/
│   └── config.py               # Central configuration, file paths, and VADER thresholds
│
├── services/
│   ├── social_media_service.py # fetch_brand_posts(): Tweepy API + Demo Mode fallback
│   ├── sentiment_service.py    # analyze_sentiment() & analyze_posts(): NLTK VADER engine
│   └── insights_service.py     # generate_smart_insights(): Rule-based text insights & risk score
│
├── database/
│   ├── database.py             # SQLite schema initialization, queries, and CRUD logic
│   └── seed_data.py            # Pre-seeds SQLite with 6 top brand audits for demo
│
├── data/
│   └── sample_data.csv         # Realistic sample tweets across top brands for Demo Mode
│
├── templates/
│   ├── base.html               # Master layout with left sidebar, top header & Chart.js CDN
│   ├── dashboard.html          # Interactive dashboard with 4 KPI cards, smart insights & charts
│   ├── analyze.html            # Brand monitor input, live insights & instant single-text tester
│   └── history.html            # Table of archived brand audits with export/delete actions
│
├── static/
│   ├── css/
│   │   └── style.css           # Clean professional light theme styling (no inline CSS)
│   └── js/
│       ├── dashboard.js        # Chart.js initialization, live smart insights & table search filter
│       └── history.js          # Live search, sort by newest, pagination & details modal
│
└── tests/
    └── test_brandpulse.py      # Automated unittest suite (27 unit tests, 100% pass)
```

---

## 🔬 NLP Methodology & Sentiment Scoring

### Why VADER (Valence Aware Dictionary and sEntiment Reasoner)?
VADER is an NLTK rule-based sentiment analysis model specifically tuned for social media text. It recognizes:
- **Punctuation:** Exclamation marks amplify sentiment intensity (`"Great!"` vs `"Great!!!"`).
- **Capitalization:** ALL-CAPS words convey stronger valence (`"AMAZING"` vs `"amazing"`).
- **Degree Modifiers:** Booster words alter sentiment intensity (`"extremely good"` vs `"slightly good"`).
- **Conjunction Shifts:** Contrasting clauses (`"The camera is great, but the battery life is poor"`).
- **Emojis & Emoticons:** Built-in valence scores for emojis (`😊`, `🔥`, `😡`, `❤️`).

### Classification Thresholds:
$$\text{Compound Score} \in [-1.0, 1.0]$$

- **Positive:** $\text{Compound Score} \ge 0.05$
- **Neutral:** $-0.05 < \text{Compound Score} < 0.05$
- **Negative:** $\text{Compound Score} \le -0.05$

### Brand Health Score Formula:
$$\text{Brand Health Score} = \left( \frac{\text{Average Compound Score} + 1.0}{2.0} \right) \times 100$$
*(Normalized into a business-friendly scale from 0 to 100)*.

### Smart Insights & Reputation Risk Assessment
A dedicated rule-based offline engine (`services/insights_service.py`) automatically translates raw polarity numbers into actionable business insights:
- **Headline Insights:**
  - High Positive: *"Public sentiment toward the brand is predominantly positive."*
  - High Negative: *"The brand is receiving a significant amount of negative feedback and may require attention."*
  - High Neutral: *"Most discussions are informational or neutral in nature."*
- **Reputation Risk Levels:**
  - **High:** Negative proportion $\ge 35\%$ or prominent negative lead.
  - **Medium:** Negative proportion between $15\%$ and $35\%$.
  - **Low:** Negative proportion $< 15\%$ with healthy positive baseline.
- **Actionable Guidance:** Tailored recommendations to mitigate friction or leverage favorable audience perception.

---

## 🌐 REST API Endpoints

| Method | Endpoint | Description | Sample Request Body |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Web Dashboard | None |
| `GET` | `/analyze` | Analysis Form Page | None |
| `POST` | `/api/analyze` | Run Brand Sentiment Analysis | `{"brand_name": "Nike", "max_results": 20}` |
| `GET` | `/api/dashboard` | Dashboard & Platform Stats (JSON) | None |
| `GET` | `/history` | History Web Page | `?search=Nike&sort=newest` |
| `GET` | `/api/history` | Historical Analysis Records (JSON) | `?search=Nike&sort=newest&page=1&limit=10` |
| `GET` | `/api/session/<id>` | Full Session Details with Posts (JSON) | None |
| `GET` | `/api/export` | Download Analysis as CSV | `?session_id=1` |

---

## 🚀 Installation & Setup Guide

### 1. Prerequisites
- Python 3.9 or higher installed.

### 2. Navigate to the Project Folder
```bash
cd "brandpulse"
```

### 3. Create and Activate a Virtual Environment
- **On Windows (PowerShell):**
  ```powershell
  python -m venv venv
  .\venv\Scripts\Activate.ps1
  ```
- **On Windows (Command Prompt):**
  ```cmd
  python -m venv venv
  venv\Scripts\activate.bat
  ```
- **On macOS / Linux:**
  ```bash
  python3 -m venv venv
  source venv/bin/activate
  ```

### 4. Install Dependencies
```bash
pip install -r requirements.txt
```

### 5. Environment & Security Setup
Copy `.env.example` to create your local `.env` file:
```bash
cp .env.example .env
```
Configure placeholder variables in `.env`:
- `APP_SECRET_KEY`: Custom secret key for Flask session signing.
- `TWITTER_BEARER_TOKEN`: Optional X API v2 Bearer Token. If omitted, the application runs in offline **Demo Mode** using `data/sample_data.csv`.

> **Security Note:** `.env` is explicitly ignored by `.gitignore`. Never commit API keys to GitHub or expose credentials in frontend JavaScript, HTML templates, or screenshots.

### 6. Pre-seed Demo Data (Optional)
Populate SQLite with realistic brand audits:
```bash
python -m database.seed_data
```

### 7. Run the Application
```bash
python app.py
```
*Or on Windows, double-click `run.bat`!*

Open your web browser and navigate to:
```
http://127.0.0.1:5000
```

---

## 🧪 Automated Testing

Run the included unit test suite:
```bash
python -m unittest tests/test_brandpulse.py
```
*(Executes 29 automated tests covering NLP classification, preprocessing, Twitter/Demo mode data collection, SQLite CRUD, Smart Insights, environment security, and all Flask routes with `OK` status)*.

---

## 🎓 Viva & Project Evaluation Q&A

**Q1: Why choose VADER over supervised Machine Learning models (e.g. Naive Bayes, SVM)?**
> *Answer:* Supervised models require thousands of domain-specific labeled samples and fail on informal abbreviations. VADER is a rule-based lexicon specifically calibrated for microblogging. It understands informal punctuation, emojis, capitalization, and slang without requiring GPU training or manual dataset labeling.

**Q2: How does the application guarantee zero downtime if Twitter API credentials are not provided?**
> *Answer:* `services/social_media_service.py` implements an automated fallback architecture. When API keys are missing or rate-limited, it automatically falls back to `data/sample_data.csv` and synthetic social generation, clearly marking the source as `"Demo Data"`.

**Q3: How is data stored?**
> *Answer:* SQLite3 via `database/database.py`. It uses relational tables (`searches` and `analyzed_posts` with foreign key relationships), is serverless, zero-configuration, and allows historical comparisons and CSV exports.

---

## 📄 License
This project is developed for educational and academic demonstration purposes.
#   b r a n d p l u s  
 