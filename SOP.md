# SOP: Weekly PPC Search Term Review (Pinecrest Outdoor)

**Who:** Marketing team member (no coding needed) **When:** Every Monday **Time:** about 15 minutes

## 1. Download the report from Google Ads
1. Google Ads > **Campaigns > Insights and reports > Search terms**.
2. Date range: **Last 7 days**.
3. Make sure these columns are shown: Search term, Campaign, Clicks, Cost, Conversions, Conv. value.
4. Click **Download > .csv** and save it into the `ppc\data` folder, e.g. `search_terms_2026-12-14.csv`.

## 2. Run the review
1. Open **Command Prompt**.
2. Type these lines, pressing Enter after each:
   `cd path\to\ppc`
   `.venv\Scripts\activate`
   `python ppc_review.py data\search_terms_2026-12-14.csv`
3. You should see three lists: NEGATIVE, ADD, WATCH, and three "Saved:" lines.

## 3. Check the results (5 minutes)
Open `output\..._review_....csv` in Excel.
- Read every **NEGATIVE** row. If a term is actually one we want (e.g. a product we just started selling), delete it from the negatives file.
- Pay extra attention to rows where **Decided by = AI**.
- **WATCH** rows: no action. They will be checked again next week.

## 4. Upload to Google Ads
1. Open **Google Ads Editor** > **Account > Import > From file**.
2. Import `..._negatives_....csv` (negative keywords), then `..._new_keywords_....csv` (new keywords).
3. Review the changes, then click **Post**.

## If something goes wrong
| Message | What to do |
|---|---|
| `column for 'cost' not found` | Columns are missing from the download. Repeat step 1.3. |
| `No GROQ_API_KEY found` | Rules still worked. Ask the owner to check the `.env` file. |
| `AI step skipped (...)` | Rules still worked. Groq may be down or at its free limit. Run again later or use the results as they are. |

## Changing the rules
Open `config.json` in Notepad to add a competitor brand, a word to block, or a product we don't sell. Save and run again.
