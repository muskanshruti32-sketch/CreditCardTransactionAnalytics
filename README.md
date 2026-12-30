# Credit Card Transaction Analytics

An end-to-end pipeline that generates, cleans, stores and analyses credit card transactions.

> **All data is synthetic.** Customers and transactions are randomly generated. Merchant and city
> names are only labels; nothing here describes real spending or real companies.

## Features
- Synthetic data: 50,500 raw rows (about 50,000 transactions plus duplicates), 1,000 customers, 2024-2025, fixed seed
- Cleaning with a rejected-rows file (with reasons) and a data-quality report
- MySQL schema, repeatable loading (upsert) and queries using CTEs and window functions
- RFM segmentation (scores 1-5, named segments)
- Category, merchant, month, weekday and festival analysis
- Matplotlib charts saved as PNG
- Streamlit dashboard

## Tech stack
Python 3.10+, Pandas, NumPy, Matplotlib, MySQL 8.0.19+, SQLAlchemy, PyMySQL, pytest

## Folder structure
```
credit-card-transaction-analytics/
├── data/        festivals.csv (editable); generated CSVs appear here
├── src/         generate, clean, rfm, analysis, charts, insights, database, config
├── sql/         schema.sql, queries.sql
├── tests/       pytest tests
├── outputs/     reports and charts/
├── main.py
├── app.py       Streamlit dashboard
└── requirements.txt, .env.example, .gitignore, LICENSE
```

## Setup
```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### MySQL (optional)
1. Install and start MySQL 8.0.19 or newer.
2. In the `mysql` shell, as an admin, create a user (choose your own password):
   ```sql
   CREATE USER 'cc_user'@'localhost' IDENTIFIED BY 'choose_a_password';
   GRANT ALL PRIVILEGES ON credit_card_analytics.* TO 'cc_user'@'localhost';
   ```
3. `cp .env.example .env` (Windows: `copy .env.example .env`) and fill in your values.

The pipeline creates the database and tables itself. `.env` is ignored by git.

## How to run
```bash
python main.py             # full pipeline, including MySQL
python main.py --skip-db   # without MySQL
pytest                     # tests
python -m streamlit run app.py   # dashboard in the browser
```

## Outputs
| File | Content |
|---|---|
| `data/rejected_rows.csv` | Rejected rows with reasons |
| `outputs/data_quality_report.md` | Data-quality summary |
| `outputs/rfm_segments.csv` | RFM scores and segment per customer |
| `outputs/insights.md` | Insights built from the results |
| `outputs/sql_results/` | Query results (MySQL runs only) |

## How it works
- **Cleaning:** invalid rows are rejected; a missing merchant or city becomes `Unknown`. Duplicates are
  checked after validation, so a good copy is not lost because of a bad one.
- **Net spend:** purchases minus refunds.
- **RFM:** Recency = days since the last purchase, Frequency = number of purchases, Monetary = net spend.
  Each is scored by percentile rank. With `FM = (F + M) / 2`, the first matching rule wins:

  | Segment | Rule |
  |---|---|
  | Champions | R >= 4 and FM >= 4 |
  | Loyal Customers | R >= 3 and FM >= 3 |
  | New or Promising | R >= 4 |
  | At Risk | R <= 2 and FM >= 3 |
  | Hibernating | R <= 2 |
  | Needs Attention | everything else |

  "New or Promising" means recent but low frequency/value; it does not check the joining date.
- **Festivals:** edit `data/festivals.csv`. The dates supplied are approximate windows, so check them
  before relying on them. Periods are compared by average **daily** spend against all other days.
- **Re-running:** primary keys plus `ON DUPLICATE KEY UPDATE` prevent duplicate rows. Rows already in
  the database are not deleted, so empty the tables if you change the generator settings.

## Sample charts
![Monthly spend](outputs/charts/monthly_spend.png)
![Category spend](outputs/charts/category_spend.png)
![Top merchants](outputs/charts/top_merchants.png)
![Weekday spend](outputs/charts/weekday_spend.png)
![Festival spend](outputs/charts/festival_spend.png)
![RFM segments](outputs/charts/rfm_segments.png)

## Key insights
From a run with the default seed (synthetic data):

- 1,750 of 50,500 raw rows were rejected; 48,750 clean rows remain.
- Total net spend is INR 78,519,725.
- Shopping is the largest category (22.9% of net spend).
- Flipkart is the top merchant by net spend.
- 2024-10 is the highest-spending month (INR 4,543,675).
- Sunday has the highest average daily spend and Friday the lowest.
- Average daily spend on festival days is -2.2% compared with non-festival days.
- Champions are 218 of 992 customers and account for 42.5% of net spend.
- 141 customers are At Risk.

Festival periods are mixed: Diwali is +19.9% and Durga Puja and Dussehra +9.1% against
non-festival days, while Ganesh Chaturthi is -19.1% and Christmas and New Year -18.1%.

**Read these with care.** The generator deliberately adds more transactions on weekends and in
October-November, and makes some customers stop spending. It has no festival-specific effect. So the
Diwali and Durga Puja results mostly reflect the October-November boost, and the pipeline is only
rediscovering patterns that were put into the data.

Category and merchant rankings also follow from the generator's chosen category frequencies and typical
amounts, and the lower spend in 2025 is consistent with the customers it makes inactive. The top three
merchants are nearly level, so their order means little.
