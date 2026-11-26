# retail-sales-analysis
# UrbanCart GCC Quick-Commerce Analytics

An end-to-end data analytics portfolio project using a realistic synthetic dataset of **42,000 grocery-delivery orders** across six GCC cities from January 2024 through December 2025.

The project demonstrates data generation, SQL cleaning, analytical SQL, exploratory data analysis in Python, business interpretation, and reproducible reporting. All customers, orders, and business results are fictional.

## Business problem

UrbanCart is a fictional quick-commerce grocery platform operating in Manama, Riyadh, Dubai, Doha, Kuwait City, and Muscat. Management wants to grow revenue without sacrificing delivery reliability or contribution margin.

The analysis answers five questions:

1. How are order volume, revenue, and contribution margin changing over time?
2. Which cities and categories create the most value?
3. Do promotions increase valuable demand or dilute profitability?
4. Which operating conditions cause late deliveries and weaker ratings?
5. How do Ramadan, customer segment, and substitutions affect performance?

## Dataset

The raw CSV contains **42,180 rows**, including 180 deliberately duplicated records. SQL cleaning produces **42,000 unique orders** and standardizes inconsistent categories, replaces invalid delivery durations, handles missing segments and ratings, converts data types, and adds analytical fields.

The generator models relationships rather than filling columns independently. Examples include:

- Higher Ramadan demand and basket value
- 2025 year-on-year growth
- City-specific order mix and basket economics
- Longer deliveries during peak hours, rain, extreme heat, and heavy traffic
- Lower ratings after long deliveries and item substitutions
- Promotion uptake that varies by customer segment and season
- Category-specific product costs and city-specific delivery economics

See [data_dictionary.md](data_dictionary.md) for field definitions.

## Project structure

```text
gcc_quick_commerce_portfolio/
├── data/
│   ├── raw/gcc_grocery_delivery_orders_raw.csv
│   └── processed/orders_clean.csv
├── charts/
│   ├── 01_monthly_revenue.png
│   ├── 02_city_margin.png
│   ├── 03_delivery_heatmap.png
│   ├── 04_promotion_margin.png
│   ├── 05_rating_vs_delivery.png
│   └── 06_category_margin.png
├── python/eda_analysis.py
├── sql/
│   ├── 01_create_raw_table.sql
│   ├── 02_clean_transform.sql
│   └── 03_analysis_queries.sql
├── src/generate_data.py
├── analysis_summary.json
├── data_dictionary.md
├── requirements.txt
└── README.md
```

## Tools used

- **PostgreSQL:** staging, deduplication, validation, transformation, indexing, window functions, filtered aggregates, CTEs, cohort analysis, and Pareto analysis
- **Python:** pandas, NumPy, Matplotlib, and Seaborn
- **Git/GitHub:** version control and portfolio presentation

## How to reproduce the project

### 1. Create the Python environment

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Regenerate the raw data

The repository already includes the generated dataset. To reproduce it from the fixed seed:

```bash
python src/generate_data.py
```

### 3. Load and clean the data in PostgreSQL

```bash
psql -d your_database -f sql/01_create_raw_table.sql
```

Then open `psql` from the project root and import the CSV:

```sql
\copy urbancart.orders_raw FROM 'data/raw/gcc_grocery_delivery_orders_raw.csv' CSV HEADER;
```

Run the transformation and analytical queries:

```bash
psql -d your_database -f sql/02_clean_transform.sql
psql -d your_database -f sql/03_analysis_queries.sql
```

To export the SQL-cleaned table for Python instead of using the included processed CSV:

```sql
\copy urbancart.orders_clean TO 'data/processed/orders_clean_from_sql.csv' CSV HEADER;
```

### 4. Reproduce the EDA

```bash
python python/eda_analysis.py
```

The script applies an equivalent pandas cleaning workflow, writes the processed CSV, generates all six charts, and updates `analysis_summary.json`.

## Data-cleaning approach

The SQL pipeline follows a raw-to-clean pattern:

1. Load every source field as text into `urbancart.orders_raw`.
2. Trim identifiers and labels.
3. Standardize city names and payment-method spelling.
4. Convert timestamps, booleans, integers, and monetary fields.
5. Replace the `-1` delivery-time sentinel with `NULL`.
6. Preserve unrated orders as `NULL` instead of treating them as zero.
7. Deduplicate orders with `ROW_NUMBER()`.
8. Validate identifiers, value ranges, and discount logic.
9. Add month, hour, peak-period, promotion, and margin fields.
10. Add indexes for date, city, and customer analysis.

## Exploratory analysis

### Revenue growth and seasonality

![Monthly delivered revenue](charts/01_monthly_revenue.png)

- Delivered revenue increased from **$655,701.67 in 2024 to $779,092.71 in 2025**, a **18.8% year-on-year increase**.
- March 2025 was the strongest month, generating **$89,031.32** in delivered revenue.
- Ramadan orders achieved an **11.2% higher average order value** than non-Ramadan orders.

### Geographic profitability

![Contribution margin by city](charts/02_city_margin.png)

- Dubai generated the highest total contribution margin at **$51,478.34**.
- Riyadh produced more orders than Dubai but a lower margin. Its average delivery time was **38.8 minutes**, compared with **32.6 minutes** in Dubai.
- This gap suggests that market size alone does not determine value; basket size and fulfillment efficiency materially affect profit.

### Delivery pressure

![Delivery heatmap](charts/03_delivery_heatmap.png)

- **Rain combined with high traffic** produced the longest average delivery time.
- Overall on-time performance was **89.47%**, using a 45-minute service target.
- The city and condition breakdown can support rider scheduling, delivery-radius decisions, and dynamic customer promises.

### Promotion profitability

![Promotion margin](charts/04_promotion_margin.png)

- Non-promoted delivered orders averaged **$4.60** contribution margin.
- Promoted delivered orders averaged only **$0.92**, a difference of **$3.68 per order**.
- Promotions also had a lower average order value in this synthetic scenario: **$32.06** versus **$36.04** without a promotion.
- This is descriptive evidence, not proof that promotions caused lower margins. Customer selection and campaign targeting may explain part of the gap.

### Customer experience

![Rating versus delivery](charts/05_rating_vs_delivery.png)

- The average submitted rating was **4.60 out of 5**.
- Orders without substitutions averaged a **4.65** rating, compared with **4.43** for orders containing at least one substitution.
- Ratings decline as delivery time rises, indicating that availability accuracy and last-mile speed are linked customer-experience priorities.

### Category economics

![Category margin](charts/06_category_margin.png)

- Meat & Seafood contributed the most total margin at **$27,439.04**, followed by Personal Care and Pantry.
- Dairy & Eggs was nearly break-even at **$115.46**, despite meaningful order volume.
- Category strategy should therefore consider variable profit, not revenue or order count alone.

## Recommendations

1. **Redesign broad promotions.** Replace blanket discounts with segment-level tests, minimum-basket thresholds, and category-funded offers. Track incremental margin, not only redemption and revenue.
2. **Protect Riyadh service levels.** Add peak-hour rider capacity, tighten delivery zones during high traffic, and test more accurate estimated delivery times.
3. **Prepare for Ramadan earlier.** Increase inventory and delivery capacity before the seasonal peak, especially for high-margin categories.
4. **Reduce substitutions.** Improve inventory accuracy for frequently substituted products and let customers preselect acceptable alternatives.
5. **Review Dairy & Eggs economics.** Investigate supplier terms, spoilage, picking cost, and pricing. Use the category as a basket builder only if its cross-category benefit offsets its weak direct margin.
6. **Create an operations alert.** Flag rain, high traffic, and peak demand together so teams can temporarily reduce delivery radius or increase the promised delivery window.

## SQL skills demonstrated

- Defensive type conversion and category normalization
- Duplicate removal with `ROW_NUMBER()`
- Conditional aggregation with `FILTER`
- Window functions for year-on-year growth and cumulative profit share
- Customer cohort retention using first-order month
- Derived operational and financial KPIs
- Data-quality tests and performance indexes

## Limitations

- The data is synthetic and should not be used to estimate the real performance of any company or GCC market.
- Promotion comparisons are observational. A randomized test or causal method would be required to estimate incremental lift.
- Contribution margin excludes fixed costs, taxes, and city-specific currency effects.
- Customer ratings are voluntary, so the rated-order sample may differ from all delivered orders.
- The model uses simplified Ramadan dates and weather categories for portfolio analysis.

## Suggested next steps

- Build a Power BI dashboard with executive, customer, and operations pages.
- Add an A/B-test design for promotion targeting.
- Train a cancellation-risk model and evaluate precision, recall, and calibration.
- Add spatial zones and rider-level data for delivery-capacity analysis.

## About this project

This project was designed as a portfolio case study to demonstrate how an analyst moves from messy source data to a clear business recommendation. The dataset is reproducible with `SEED = 20260917` in `src/generate_data.py`.
