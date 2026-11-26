"""Reproduce the EDA charts from the cleaned UrbanCart dataset."""

from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "gcc_grocery_delivery_orders_raw.csv"
CLEAN = ROOT / "data" / "processed" / "orders_clean.csv"
CHARTS = ROOT / "charts"


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """Python equivalent of the SQL cleaning layer for reproducible charting."""
    df = df.copy()
    df.columns = df.columns.str.strip().str.lower()
    df = df.drop_duplicates(subset="order_id", keep="last")
    df["order_timestamp"] = pd.to_datetime(df["order_timestamp"], errors="coerce")
    df["city"] = df["city"].str.strip().str.title().replace({"Kuwait City":"Kuwait City"})
    df["payment_method"] = df["payment_method"].str.replace("_", " ").str.title()
    df["customer_segment"] = df["customer_segment"].fillna("Unknown").str.title()
    df["delivery_minutes"] = pd.to_numeric(df["delivery_minutes"], errors="coerce").replace(-1, np.nan)
    numeric = ["loyalty_score","items_count","gross_merchandise_value_usd","discount_usd",
               "delivery_fee_usd","net_revenue_usd","substituted_items","customer_rating",
               "cogs_usd","fulfillment_cost_usd","delivery_cost_usd","refund_usd","contribution_margin_usd"]
    for col in numeric:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["order_date"] = df["order_timestamp"].dt.date
    df["order_month"] = df["order_timestamp"].dt.to_period("M").dt.to_timestamp()
    df["used_promotion"] = df["promo_code"].ne("NONE")
    df["is_ramadan"] = df["is_ramadan"].eq("Yes")
    df["on_time_flag"] = df["on_time_delivery"].eq("Yes")
    df["cancelled_flag"] = df["order_status"].eq("Cancelled")
    df["contribution_margin_pct"] = df["contribution_margin_usd"] / df["net_revenue_usd"].replace(0,np.nan)
    return df


def save_chart(name: str):
    plt.tight_layout()
    plt.savefig(CHARTS / name, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close()


def main():
    CHARTS.mkdir(parents=True, exist_ok=True)
    CLEAN.parent.mkdir(parents=True, exist_ok=True)
    df = clean_data(pd.read_csv(RAW))
    df.to_csv(CLEAN, index=False)
    delivered = df[df["order_status"].eq("Delivered")].copy()

    sns.set_theme(style="whitegrid", context="talk")
    navy, teal, coral = "#17324D", "#1F9E89", "#E76F51"

    monthly = delivered.groupby("order_month").agg(orders=("order_id","count"), revenue=("net_revenue_usd","sum"), margin=("contribution_margin_usd","sum")).reset_index()
    fig, ax1 = plt.subplots(figsize=(12,6))
    ax1.plot(monthly["order_month"], monthly["revenue"], color=navy, marker="o", linewidth=2.4)
    ax1.set(title="Monthly delivered revenue", xlabel="", ylabel="Revenue (USD)")
    ax1.tick_params(axis="x", rotation=45)
    save_chart("01_monthly_revenue.png")

    city = df.groupby("city").agg(orders=("order_id","count"), avg_delivery=("delivery_minutes","mean"), cancellation_rate=("cancelled_flag","mean"), margin=("contribution_margin_usd","sum")).sort_values("margin",ascending=False).reset_index()
    plt.figure(figsize=(10,6))
    sns.barplot(data=city, x="margin", y="city", color=teal)
    plt.title("Contribution margin by city"); plt.xlabel("Contribution margin (USD)"); plt.ylabel("")
    save_chart("02_city_margin.png")

    ops = delivered.groupby(["traffic_level","weather_condition"], observed=True).agg(avg_delivery=("delivery_minutes","mean"), orders=("order_id","count")).reset_index()
    pivot = ops.pivot(index="weather_condition", columns="traffic_level", values="avg_delivery").reindex(columns=["Low","Medium","High"])
    plt.figure(figsize=(9,6)); sns.heatmap(pivot, annot=True, fmt=".1f", cmap="YlOrRd", cbar_kws={"label":"Minutes"})
    plt.title("Average delivery time by operating condition"); plt.xlabel("Traffic"); plt.ylabel("Weather")
    save_chart("03_delivery_heatmap.png")

    promo = delivered.groupby(["customer_segment","used_promotion"]).agg(aov=("net_revenue_usd","mean"), avg_margin=("contribution_margin_usd","mean"), orders=("order_id","count")).reset_index()
    promo["Promotion"] = promo["used_promotion"].map({True:"Promoted",False:"No promotion"})
    plt.figure(figsize=(11,6)); sns.barplot(data=promo, x="customer_segment", y="avg_margin", hue="Promotion", palette=[navy,coral])
    plt.title("Average contribution margin by segment and promotion use"); plt.xlabel(""); plt.ylabel("Average margin per order (USD)")
    save_chart("04_promotion_margin.png")

    rating = delivered.dropna(subset=["customer_rating","delivery_minutes"])
    bins = pd.cut(rating["delivery_minutes"], [0,25,35,45,55,100], labels=["≤25","26–35","36–45","46–55","56+"])
    rating_by_time = rating.assign(delivery_band=bins).groupby("delivery_band", observed=True)["customer_rating"].mean().reset_index()
    plt.figure(figsize=(9,5)); sns.lineplot(data=rating_by_time, x="delivery_band", y="customer_rating", marker="o", color=coral, linewidth=3)
    plt.ylim(1,5); plt.title("Customer rating falls as delivery time rises"); plt.xlabel("Delivery minutes"); plt.ylabel("Average rating")
    save_chart("05_rating_vs_delivery.png")

    category = df.groupby("primary_category")["contribution_margin_usd"].sum().sort_values(ascending=False).reset_index()
    plt.figure(figsize=(11,7)); sns.barplot(data=category, x="contribution_margin_usd", y="primary_category", color=navy)
    plt.title("Contribution margin by primary category"); plt.xlabel("Contribution margin (USD)"); plt.ylabel("")
    save_chart("06_category_margin.png")

    # Headline results consumed by README and useful for automated validation.
    ramadan = delivered.groupby("is_ramadan").agg(aov=("net_revenue_usd","mean"), orders=("order_id","count"))
    summary = {
        "raw_rows": int(len(pd.read_csv(RAW))), "clean_orders": int(len(df)),
        "delivered_orders": int(len(delivered)), "total_delivered_revenue": round(float(delivered["net_revenue_usd"].sum()),2),
        "total_contribution_margin": round(float(df["contribution_margin_usd"].sum()),2),
        "cancellation_rate_pct": round(float(df["cancelled_flag"].mean()*100),2),
        "on_time_rate_pct": round(float(delivered["on_time_flag"].mean()*100),2),
        "average_rating": round(float(delivered["customer_rating"].mean()),2),
        "ramadan_aov_lift_pct": round(float((ramadan.loc[True,"aov"]/ramadan.loc[False,"aov"]-1)*100),1),
        "top_margin_city": str(city.iloc[0]["city"]),
        "worst_delay_condition": f"{ops.sort_values('avg_delivery',ascending=False).iloc[0]['weather_condition']} / {ops.sort_values('avg_delivery',ascending=False).iloc[0]['traffic_level']} traffic",
    }
    (ROOT / "analysis_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
