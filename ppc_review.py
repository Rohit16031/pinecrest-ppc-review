"""
Pinecrest Outdoor - PPC Search Term Review
------------------------------------------
Reads a Google Ads search term report (CSV) and decides for every term:
  NEGATIVE  -> block it (add as negative keyword)
  ADD       -> target it (add as new keyword)
  WATCH     -> not enough evidence yet, check again next week

How it decides:
  1. Rules (config.json) make the decision - fast, predictable, testable.
  2. AI (optional) reviews WATCH terms for bad intent the rules missed,
     and writes a clear one-line reason for every decision.
     Uses free open-source Llama on Groq (free tier).
     No AI available? It still runs and uses rule-based reasons.

Usage:
  python ppc_review.py data/search_terms_week1.csv
"""

import csv
import json
import os
import sys
from datetime import date

CONFIG_FILE = "config.json"
OUTPUT_DIR = "output"

# Column names accepted (handles small differences in exported reports)
COLUMN_ALIASES = {
    "term": ["search term", "search_term", "query"],
    "campaign": ["campaign"],
    "clicks": ["clicks"],
    "cost": ["cost (usd)", "cost", "spend"],
    "conversions": ["conversions", "conv.", "conv"],
    "value": ["conv. value (usd)", "conv. value", "conversion value", "conv value"],
}


# ---------------------------------------------------------------- loading
def load_config():
    with open(CONFIG_FILE, encoding="utf-8") as f:
        return json.load(f)


def to_number(text):
    text = str(text).replace("$", "").replace(",", "").strip()
    return float(text) if text else 0.0


def load_report(path):
    with open(path, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        headers = {h.lower().strip(): h for h in reader.fieldnames}
        mapping = {}
        for key, aliases in COLUMN_ALIASES.items():
            match = next((headers[a] for a in aliases if a in headers), None)
            if match is None:
                sys.exit(f"ERROR: column for '{key}' not found. Columns in file: {reader.fieldnames}")
            mapping[key] = match

        rows = []
        for r in reader:
            term = r[mapping["term"]].strip()
            if not term:
                continue
            rows.append({
                "term": term,
                "campaign": r[mapping["campaign"]].strip(),
                "clicks": int(to_number(r[mapping["clicks"]])),
                "cost": to_number(r[mapping["cost"]]),
                "conversions": to_number(r[mapping["conversions"]]),
                "value": to_number(r[mapping["value"]]),
            })
    return rows


# ---------------------------------------------------------------- rules
def contains_word(term, phrase):
    """Whole-word match, so 'rent' does not match 'current'."""
    words = f" {term.lower()} "
    return f" {phrase.lower()} " in words


def apply_rules(row, cfg):
    t = cfg["thresholds"]
    term = row["term"]
    roas = row["value"] / row["cost"] if row["cost"] > 0 else 0.0
    row["roas"] = round(roas, 2)

    # 1. Wrong intent words
    for word, why in cfg["negative_intent_words"].items():
        if contains_word(term, word):
            return "NEGATIVE", f"Contains '{word}': {why.lower()}."

    # 2. Competitor brand
    for brand in cfg["competitor_brands"]:
        if contains_word(term, brand):
            return "NEGATIVE", f"Searching for competitor brand '{brand}', which we don't sell."

    # 3. Product we don't sell
    for item in cfg["products_not_sold"]:
        if contains_word(term, item):
            return "NEGATIVE", f"Looking for '{item}' products, which are not in our catalog."

    # 4. Spending money with zero sales
    if row["conversions"] == 0 and row["cost"] >= t["wasted_spend_min_cost"] \
            and row["clicks"] >= t["wasted_spend_min_clicks"]:
        return "NEGATIVE", f"Spent ${row['cost']:.2f} on {row['clicks']} clicks with no sales."

    # 5. Converting well
    if row["conversions"] >= t["min_conversions_to_add"] and roas >= t["min_roas_to_add"]:
        return "ADD", f"{row['conversions']:g} sale(s), ${row['value']:.2f} revenue on ${row['cost']:.2f} spend ({roas:.1f}x return)."

    # 6. Not enough evidence
    if row["conversions"] > 0:
        return "WATCH", f"Sells, but only {roas:.1f}x return (target {t['min_roas_to_add']}x); review bids."
    return "WATCH", f"Only ${row['cost']:.2f} spent with no sales yet; not enough data."


# ---------------------------------------------------------------- AI layer
AI_PROMPT = """You are a Google Ads analyst for Pinecrest Outdoor, an online shop that SELLS camping gear
(tents, camping stoves, sleeping bags, trekking poles). Below are search terms with a decision
already made by rules, plus a short technical rule_note.
For each term:
1. If the decision is WATCH and the searcher clearly does NOT want to buy camping gear from us
   (e.g. wants info, a place, a job, a rental, a competitor), change it to NEGATIVE.
   Never change NEGATIVE or ADD decisions.
2. Write a NEW one-line reason (max 20 words) in your own words for a non-technical marketer.
   Explain what the searcher wants and why we block/add/watch it. Do NOT copy the rule_note.
   For ADD and WATCH, include the sales value and return (roas, e.g. 9.3x). For NEGATIVE with spend, mention the cost.
   Use only the numbers given; do not invent numbers.
3. Copy the "term" value exactly as given.
Return ONLY JSON: {"results": [{"term": "...", "decision": "...", "reason": "..."}]}

Terms:
"""


def load_env_file(path=".env"):
    """Read KEY=value lines from .env so the key doesn't need typing every time."""
    if not os.path.exists(path):
        return
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"'))


def pick_provider():
    """Groq (free tier, open-source Llama) by default. AI_PROVIDER=ollama|none to change."""
    choice = os.getenv("AI_PROVIDER", "groq").lower()
    if choice == "none":
        print("AI switched off (AI_PROVIDER=none) -> using rule-based reasons only.")
        return None
    if choice == "ollama":
        return ("Ollama (local)", os.getenv("OLLAMA_URL", "http://localhost:11434/v1"),
                "ollama", os.getenv("AI_MODEL", "llama3.2:3b"))
    key = os.getenv("GROQ_API_KEY")
    if not key or key.startswith("paste"):
        print("No GROQ_API_KEY found (put it in the .env file) -> using rule-based reasons only.")
        return None
    return ("Groq", "https://api.groq.com/openai/v1", key,
            os.getenv("AI_MODEL", "openai/gpt-oss-20b"))


def parse_json(text):
    """Small local models sometimes add extra text around the JSON - cut it out."""
    start, end = text.find("{"), text.rfind("}")
    return json.loads(text[start:end + 1])


def ai_review(rows):
    provider = pick_provider()
    if provider is None:
        return rows
    name, base_url, key, model = provider
    try:
        from openai import OpenAI  # used only as a client; works with Groq and Ollama
        client = OpenAI(base_url=base_url, api_key=key, timeout=120)
        payload = [{"term": r["term"], "campaign": r["campaign"], "clicks": r["clicks"],
                    "cost": r["cost"], "conversions": r["conversions"], "value": r["value"],
                    "roas": r["roas"], "decision": r["decision"], "rule_note": r["reason"]}
                   for r in rows]
        print(f"AI review using {name}, model {model} ...")
        resp = client.chat.completions.create(
            model=model,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": AI_PROMPT + json.dumps(payload, indent=1)}],
        )
        data = parse_json(resp.choices[0].message.content)
        items = data.get("results", []) if isinstance(data, dict) else data
        # Match terms ignoring case and extra spaces
        results = {str(x.get("term", "")).strip().lower(): x for x in items}
        rewritten = moved = 0
        for r in rows:
            ai = results.get(r["term"].strip().lower())
            if not ai:
                continue
            new_reason = str(ai.get("reason", "")).strip()
            if new_reason and new_reason != r["reason"]:
                r["reason"] = new_reason
                rewritten += 1
            # Safety: AI may only move WATCH -> NEGATIVE, nothing else
            if r["decision"] == "WATCH" and str(ai.get("decision", "")).upper() == "NEGATIVE":
                r["decision"] = "NEGATIVE"
                r["source"] = "AI"
                moved += 1
        print(f"AI review done. AI matched {len(results)} term(s), rewrote {rewritten} reason(s), "
              f"moved {moved} term(s) from WATCH to NEGATIVE.")
    except Exception as e:  # never let the AI step break the run
        print(f"AI step skipped ({e}). Using rule-based reasons.")
    return rows


# ---------------------------------------------------------------- output
def write_outputs(rows, report_name):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    stamp = date.today().isoformat()
    base = os.path.splitext(os.path.basename(report_name))[0]

    full_path = os.path.join(OUTPUT_DIR, f"{base}_review_{stamp}.csv")
    with open(full_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Decision", "Search term", "Campaign", "Clicks", "Cost (USD)",
                    "Conversions", "Conv. value (USD)", "ROAS", "Decided by", "Reason"])
        order = {"NEGATIVE": 0, "ADD": 1, "WATCH": 2}
        for r in sorted(rows, key=lambda x: (order[x["decision"]], -x["cost"])):
            w.writerow([r["decision"], r["term"], r["campaign"], r["clicks"], f"{r['cost']:.2f}",
                        f"{r['conversions']:g}", f"{r['value']:.2f}", r["roas"],
                        r.get("source", "Rules"), r["reason"]])

    # Ready-to-upload lists for Google Ads Editor
    neg_path = os.path.join(OUTPUT_DIR, f"{base}_negatives_{stamp}.csv")
    add_path = os.path.join(OUTPUT_DIR, f"{base}_new_keywords_{stamp}.csv")
    with open(neg_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Campaign", "Keyword", "Match type"])
        for r in rows:
            if r["decision"] == "NEGATIVE":
                w.writerow([r["campaign"], r["term"], "Phrase"])
    with open(add_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Campaign", "Keyword", "Match type"])
        for r in rows:
            if r["decision"] == "ADD":
                w.writerow([r["campaign"], r["term"], "Exact"])
    return full_path, neg_path, add_path


def print_summary(rows):
    print("\n" + "=" * 80)
    for label in ("NEGATIVE", "ADD", "WATCH"):
        group = [r for r in rows if r["decision"] == label]
        print(f"\n{label} ({len(group)})")
        for r in group:
            print(f"  - {r['term']:<36} {r['reason']}")
    wasted = sum(r["cost"] for r in rows if r["decision"] == "NEGATIVE")
    print("\n" + "=" * 80)
    print(f"Spend on terms now blocked: ${wasted:.2f} this week (~${wasted * 52:,.0f} per year)")


# ---------------------------------------------------------------- main
def main():
    if len(sys.argv) < 2:
        sys.exit("Usage: python ppc_review.py <search_term_report.csv>")
    report = sys.argv[1]
    load_env_file()
    cfg = load_config()
    rows = load_report(report)
    print(f"Loaded {len(rows)} search terms from {report}")

    for r in rows:
        r["decision"], r["reason"] = apply_rules(r, cfg)

    rows = ai_review(rows)
    print_summary(rows)
    for p in write_outputs(rows, report):
        print(f"Saved: {p}")


if __name__ == "__main__":
    main()
