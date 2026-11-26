"""Generate a reproducible synthetic GCC quick-commerce order dataset."""

from pathlib import Path
import calendar
import numpy as np
import pandas as pd

SEED = 20260917
N_ORDERS = 42000
OUT = Path(__file__).resolve().parents[1] / "data" / "raw"

CITIES = {
    "Manama": {"country": "Bahrain", "weight": 0.18, "base_delivery": 29, "basket": 0.86, "weekend": {4, 5}},
    "Riyadh": {"country": "Saudi Arabia", "weight": 0.26, "base_delivery": 34, "basket": 1.05, "weekend": {4, 5}},
    "Dubai": {"country": "UAE", "weight": 0.24, "base_delivery": 28, "basket": 1.22, "weekend": {5, 6}},
    "Doha": {"country": "Qatar", "weight": 0.14, "base_delivery": 30, "basket": 1.08, "weekend": {4, 5}},
    "Kuwait City": {"country": "Kuwait", "weight": 0.11, "base_delivery": 33, "basket": 1.10, "weekend": {4, 5}},
    "Muscat": {"country": "Oman", "weight": 0.07, "base_delivery": 32, "basket": 0.94, "weekend": {4, 5}},
}


def ramadan_flag(dates: pd.Series) -> np.ndarray:
    d = pd.to_datetime(dates)
    return (((d >= "2024-03-10") & (d <= "2024-04-09")) |
            ((d >= "2025-03-01") & (d <= "2025-03-30"))).to_numpy()


def choose_weighted(rng, values, probs, size):
    return rng.choice(values, size=size, p=np.array(probs) / np.sum(probs))


def main():
    rng = np.random.default_rng(SEED)
    OUT.mkdir(parents=True, exist_ok=True)

    # Customer profiles create stable, explainable behavioral differences.
    n_customers = 6200
    customer_ids = np.array([f"CUS-{i:05d}" for i in range(1, n_customers + 1)])
    segments = choose_weighted(rng, ["Budget", "Family", "Convenience", "Premium"], [.31, .30, .25, .14], n_customers)
    loyalty = np.clip(rng.normal(np.where(segments == "Premium", 760, np.where(segments == "Family", 560, 390)), 145), 20, 990).round()
    customer_weights = rng.gamma(np.where(segments == "Family", 2.4, 1.7), 1.0)
    customer_weights /= customer_weights.sum()

    # Sample dates using seasonality: year-on-year growth, weekends, Ramadan, and year-end demand.
    date_pool = pd.date_range("2024-01-01", "2025-12-31", freq="D")
    date_w = np.ones(len(date_pool), dtype=float)
    date_w *= np.where(date_pool.year == 2025, 1.19, 1.0)
    date_w *= np.where(date_pool.month.isin([11, 12]), 1.15, 1.0)
    date_w *= np.where(ramadan_flag(pd.Series(date_pool)), 1.28, 1.0)
    dates = pd.Series(rng.choice(date_pool, N_ORDERS, p=date_w/date_w.sum()))

    cities = choose_weighted(rng, list(CITIES), [v["weight"] for v in CITIES.values()], N_ORDERS)
    countries = np.array([CITIES[c]["country"] for c in cities])
    customers = rng.choice(customer_ids, N_ORDERS, p=customer_weights)
    customer_idx = np.array([int(x.split("-")[1]) - 1 for x in customers])
    seg = segments[customer_idx]
    loyalty_score = loyalty[customer_idx]

    is_ramadan = ramadan_flag(dates)
    dow = dates.dt.dayofweek.to_numpy()
    is_weekend = np.array([day in CITIES[city]["weekend"] for day, city in zip(dow, cities)])
    month = dates.dt.month.to_numpy()
    summer = np.isin(month, [6, 7, 8, 9])
    peak = rng.random(N_ORDERS) < (0.39 + 0.12*is_ramadan + 0.06*is_weekend)
    hour = np.where(peak, rng.choice([18,19,20,21,22], N_ORDERS), rng.integers(8, 24, N_ORDERS))
    minute = rng.integers(0, 60, N_ORDERS)
    order_ts = dates + pd.to_timedelta(hour, unit="h") + pd.to_timedelta(minute, unit="m")

    channels = choose_weighted(rng, ["Mobile App", "Web", "Partner App"], [.76, .16, .08], N_ORDERS)
    device_os = np.where(channels == "Web", "Web", choose_weighted(rng, ["iOS", "Android"], [.43, .57], N_ORDERS))
    category = choose_weighted(rng,
        ["Fresh Produce", "Dairy & Eggs", "Bakery", "Meat & Seafood", "Pantry", "Beverages", "Snacks", "Household", "Personal Care", "Baby"],
        [.16, .14, .09, .10, .14, .12, .09, .07, .05, .04], N_ORDERS)
    category_price = {"Fresh Produce": 3.2, "Dairy & Eggs": 3.0, "Bakery": 2.4, "Meat & Seafood": 8.2,
                      "Pantry": 3.8, "Beverages": 2.7, "Snacks": 2.2, "Household": 5.4,
                      "Personal Care": 6.3, "Baby": 8.8}
    items = np.clip(rng.poisson(np.where(seg == "Family", 8.5, np.where(seg == "Budget", 6.2, 5.0))) + 1, 1, 35)
    city_factor = np.array([CITIES[c]["basket"] for c in cities])
    unit_price = np.array([category_price[x] for x in category])
    gross = items * unit_price * city_factor * rng.lognormal(0, .24, N_ORDERS)
    gross *= np.where(is_ramadan, 1.12, 1.0)

    promo_prob = .22 + .16*(seg == "Budget") + .07*is_ramadan + .08*np.isin(month, [11,12])
    promo_used = rng.random(N_ORDERS) < promo_prob
    promo_code = np.where(~promo_used, "NONE", rng.choice(["WELCOME15", "WEEKEND10", "RAMADAN20", "FREESHIP", "LOYALTY12"], N_ORDERS))
    # Keep seasonal codes logical.
    promo_code = np.where((promo_code == "RAMADAN20") & ~is_ramadan, "WEEKEND10", promo_code)
    discount_rate = np.select([promo_code=="WELCOME15", promo_code=="WEEKEND10", promo_code=="RAMADAN20", promo_code=="LOYALTY12"], [.15,.10,.20,.12], default=0)
    discount = gross * discount_rate
    delivery_fee = np.where(promo_code == "FREESHIP", 0, np.where(gross >= 35, 0.75, 2.25))
    net_revenue = gross - discount + delivery_fee

    weather = np.where(summer, choose_weighted(rng, ["Clear", "Extreme Heat", "Dust"], [.47,.45,.08], N_ORDERS),
                       choose_weighted(rng, ["Clear", "Rain", "Dust", "Mild"], [.55,.12,.10,.23], N_ORDERS))
    base_delivery = np.array([CITIES[c]["base_delivery"] for c in cities])
    traffic = choose_weighted(rng, ["Low", "Medium", "High"], [.24,.51,.25], N_ORDERS)
    delivery_minutes = base_delivery + 6*(traffic=="High") - 3*(traffic=="Low") + 5*peak + 7*(weather=="Extreme Heat") + 10*(weather=="Rain") + rng.normal(0,5,N_ORDERS)
    delivery_minutes = np.clip(delivery_minutes, 12, 95).round()

    substitution_rate = np.clip(.035 + .018*is_ramadan + .015*np.isin(month,[11,12]) + rng.normal(0,.012,N_ORDERS), 0, .16)
    substituted_items = np.minimum(items, rng.binomial(items, substitution_rate))
    cancellation_p = .018 + .012*(traffic=="High") + .018*(delivery_minutes>55) + .012*(substituted_items>=2)
    cancelled = rng.random(N_ORDERS) < cancellation_p
    cancel_reason = np.where(~cancelled, "Not Cancelled", choose_weighted(rng,
        ["Customer Changed Mind", "Out of Stock", "Payment Failure", "Delivery Delay", "Address Issue"], [.27,.26,.17,.22,.08], N_ORDERS))
    delivered = ~cancelled
    on_time = delivered & (delivery_minutes <= 45)
    rating_base = 5.05 - .027*np.maximum(delivery_minutes-25,0) - .24*substituted_items
    rating = np.clip(np.round(rating_base + rng.normal(0,.55,N_ORDERS)),1,5)
    rating = np.where(delivered & (rng.random(N_ORDERS)<.61), rating, np.nan)

    cogs = gross * np.array([{"Fresh Produce":.66,"Dairy & Eggs":.71,"Bakery":.58,"Meat & Seafood":.76,"Pantry":.63,
                              "Beverages":.61,"Snacks":.57,"Household":.64,"Personal Care":.60,"Baby":.73}[x] for x in category])
    fulfillment = 1.20 + .27*items
    delivery_cost = 2.4 + .072*delivery_minutes + .55*(weather=="Extreme Heat") + .75*(weather=="Rain")
    refund = np.where(cancelled, net_revenue, np.where(substituted_items>0, .12*substituted_items*unit_price, 0))
    contribution = np.where(cancelled, -1.1-refund*.08, net_revenue-cogs-fulfillment-delivery_cost-refund)

    payment = choose_weighted(rng, ["Card", "Apple Pay", "Cash", "Digital Wallet", "Buy Now Pay Later"], [.42,.22,.17,.13,.06], N_ORDERS)
    new_customer = loyalty_score < 330

    df = pd.DataFrame({
        "order_id": [f"ORD-{i:07d}" for i in range(1, N_ORDERS+1)],
        "order_timestamp": order_ts.dt.strftime("%Y-%m-%d %H:%M:%S"),
        "customer_id": customers,
        "customer_segment": seg,
        "loyalty_score": loyalty_score.astype(int),
        "is_new_customer": np.where(new_customer,"Yes","No"),
        "city": cities,
        "country": countries,
        "sales_channel": channels,
        "device_os": device_os,
        "primary_category": category,
        "items_count": items,
        "gross_merchandise_value_usd": np.round(gross,2),
        "promo_code": promo_code,
        "discount_usd": np.round(discount,2),
        "delivery_fee_usd": np.round(delivery_fee,2),
        "net_revenue_usd": np.round(net_revenue,2),
        "payment_method": payment,
        "traffic_level": traffic,
        "weather_condition": weather,
        "delivery_minutes": delivery_minutes.astype(int),
        "substituted_items": substituted_items,
        "order_status": np.where(cancelled,"Cancelled","Delivered"),
        "cancellation_reason": cancel_reason,
        "on_time_delivery": np.where(cancelled,"Not Applicable",np.where(on_time,"Yes","No")),
        "customer_rating": rating,
        "cogs_usd": np.round(cogs,2),
        "fulfillment_cost_usd": np.round(fulfillment,2),
        "delivery_cost_usd": np.round(delivery_cost,2),
        "refund_usd": np.round(refund,2),
        "contribution_margin_usd": np.round(contribution,2),
        "is_ramadan": np.where(is_ramadan,"Yes","No"),
    })

    # Deliberate raw-data defects for the SQL cleaning story (~1.6% of rows).
    bad = rng.choice(df.index, 175, replace=False)
    df.loc[bad[:55], "city"] = df.loc[bad[:55], "city"].str.lower()
    df.loc[bad[55:95], "payment_method"] = df.loc[bad[55:95], "payment_method"].str.replace(" ", "_")
    df.loc[bad[95:135], "customer_segment"] = None
    df.loc[bad[135:], "delivery_minutes"] = -1
    duplicates = df.sample(180, random_state=SEED)
    df = pd.concat([df, duplicates], ignore_index=True).sample(frac=1, random_state=SEED).reset_index(drop=True)
    df.to_csv(OUT / "gcc_grocery_delivery_orders_raw.csv", index=False)
    print(f"Wrote {len(df):,} raw rows ({df['order_id'].nunique():,} unique orders).")


if __name__ == "__main__":
    main()
