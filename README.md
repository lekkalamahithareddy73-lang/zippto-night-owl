# Zippto Night Owl
Are late-night orders making or losing money? See MEMO.md.

Run locally: `pip install -r requirements.txt` then `streamlit run app.py`

- `clean.sql`: cleaning rules; `questions.sql`: the 12 queries; `ANSWERS.md`: queries with results
- `core.py`: loading, margin and experiment statistics; `app.py`: dashboard

Assumptions: margin follows cost_sheet.json and does not deduct refunds; experiment intervals are 95% normal approximations.
