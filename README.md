# Pinecrest Outdoor - Weekly PPC Search Term Review

Reads a Google Ads search term report (CSV) and sorts every search term into:
- **NEGATIVE**: block it (wrong intent, competitor brand, product we don't sell, or spend with no sales)
- **ADD**: add as a new exact-match keyword (made sales at 3x+ return on ad spend)
- **WATCH**: not enough evidence yet, check again next week

**How it works**
1. **Rules** (`config.json`) make the main decisions: fast, predictable, easy to change.
2. **AI** (open-source Llama on Groq, free tier) reviews WATCH terms for bad intent the rules missed and writes a plain-English reason for every term.
   Safety guard: the AI may only move WATCH -> NEGATIVE. It can never change a rule decision.
3. If the AI is unavailable, the script still finishes using rule-based reasons.

## Setup (one time, Command Prompt)
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    copy .env.example .env
Open `.env` in Notepad and paste your free key from https://console.groq.com/keys

## Run every week
    .venv\Scripts\activate
    python ppc_review.py data\search_terms_week1.csv

## Output (`output` folder)
| File | What it is |
|---|---|
| `*_review_*.csv` | Every term with decision, numbers, who decided (Rules/AI) and reason |
| `*_negatives_*.csv` | Negative keywords, ready to import into Google Ads Editor |
| `*_new_keywords_*.csv` | New keywords, ready to import into Google Ads Editor |

## Change the rules without touching code
Edit `config.json`: return/spend thresholds, wrong-intent words, competitor brands, products not sold.

## Options
- `set AI_PROVIDER=none` : run rules only
- `set AI_MODEL=llama-3.3-70b-versatile` : use a larger Groq model
- `set AI_PROVIDER=ollama` : run Llama locally with Ollama instead of Groq
