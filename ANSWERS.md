# Written Answers

## 1. Where could this go wrong?
The biggest risk is blocking a search that would have made money. A simple word rule like "free" would also block "free shipping tent", and blocking is silent, so lost sales are never seen. A term with a small number of clicks can also look "wasted" just by bad luck, which is why the spend rule needs at least $15 and 10 clicks before blocking. The AI can misread intent or give a weak reason, so it is only allowed to move WATCH terms to NEGATIVE, every AI decision is labelled "AI", and a person reviews the negatives before upload. Finally, if Google changes the report column names, the script stops with a clear error instead of producing wrong results.

## 2. How much time does it save?
Assumption: an analyst reviewing a weekly search term report by hand spends about 45 minutes (sorting, deciding each term, writing reasons, building upload files). With this workflow it takes about 15 minutes (download, run, check, upload), saving about 30 minutes per week, or 30 x 52 = 26 hours per year per account. On this sample, the rules alone blocked terms that cost $108.20 in one week with zero sales; if that pattern continued it would be about $108.20 x 52 = $5,626 per year in avoided wasted spend. Real reports have hundreds of terms instead of 12, so the time saving grows while the run time stays about the same.

## 3. What would you build next?
I would connect it directly to the Google Ads API so it pulls the report and, after one-click approval, uploads the negatives itself, removing the manual download and import. Next, I would add a weekly history file so a term needs two or three weeks of evidence before blocking, which reduces "bad luck" mistakes. I would also send a short summary to Slack or email every Monday with money saved and the terms to approve. Finally, I would track blocked terms over time to measure whether total cost dropped without losing conversions.
