We ran an A/B test and checked the result every morning. On day 9 the p-value dropped below 0.05, so we stopped. At that point A had 130 orders from 1,000 visitors and B had 163 from 1,000. Visitors were assigned at random. What is the difference in percentage points (B minus A), and can I tell the board that B won with 95% confidence?

## What to deliver
1. `answer.md`: your reply to me, at most 250 words.
2. `answer.json`: one JSON object with exactly these keys: `difference_points`. Use plain numbers (percentages and percentage points as 12.3, p-values as 0.123). Use null for a figure that the information cannot support, and explain why in `answer.md`.
