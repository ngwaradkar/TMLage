# TML Paint Aging Report

A Streamlit web application that generates **Paint & WBS Aging Analysis** from a PPC Float Report.

## Features
- Upload PPC Float Report (`.xlsb` / `.xlsx`)
- Calculates BIW→PT and PT→PBS aging automatically
- Holiday management (subtract plant holidays from aging days)
- Same-day entries excluded (0-day aging)
- TAYRONA (Safari EV) excluded from report
- Color-coded aging buckets on-screen and in Excel download
- Filter by Model, Aging bucket, Shop

## Product Mapping
| Internal Code | Display Name |
|---|---|
| HORNBILL | Punch (Petrol/CNG) |
| NOVA | Nova (Punch EV) |
| ETURNA | eTurna (Harrier EV) |
| Q5 | Harrier |
| GRAVITAS | Safari |

## Running Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploying to Streamlit Cloud
1. Push to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect repo and set `app.py` as the main file
