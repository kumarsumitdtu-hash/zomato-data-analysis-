"""Zomato EDA pipeline: load -> clean -> analyse -> charts + HTML report."""
import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # save charts without a display
import matplotlib.pyplot as plt
import seaborn as sns

DATA_CANDIDATES = ["data/zomato.csv.gz", "data/zomato.csv"]
OUT = "reports"
sns.set_theme(style="whitegrid")


def find_data():
    for p in DATA_CANDIDATES:
        if os.path.exists(p):
            return p
    raise FileNotFoundError(f"No data file found. Expected one of {DATA_CANDIDATES}")


def load_and_clean(path):
    df = pd.read_csv(path, low_memory=False)
    df.columns = [c.strip() for c in df.columns]
    df = df.drop_duplicates()

    if "rate" in df.columns:  # values like "4.1/5", "NEW", "-"
        df["rate"] = df["rate"].astype(str).str.split("/").str[0].str.strip()
        df["rate"] = pd.to_numeric(df["rate"], errors="coerce")
        df.loc[(df["rate"] < 0) | (df["rate"] > 5), "rate"] = float("nan")

    for col in ("online_order", "book_table"):  # keep only clean Yes/No values
        if col in df.columns:
            v = df[col].astype(str).str.strip().str.title()
            print(f"{col}: {df[col].nunique()} distinct raw values")
            df[col] = v.where(v.isin(["Yes", "No"]))

    cost = "approx_cost(for two people)"
    if cost in df.columns:  # values like "1,200"
        df["cost"] = pd.to_numeric(
            df[cost].astype(str).str.replace(",", "", regex=False), errors="coerce")
    return df


def save(name):
    print("  saving chart:", name)
    plt.tight_layout()
    plt.savefig(f"{OUT}/{name}.png", dpi=110)
    plt.close()
    return f"{name}.png"


def make_charts(df):
    """Each chart is skipped (not crashed) if its columns are missing."""
    charts, facts = [], {}

    if "rate" in df.columns and df["rate"].notna().any():
        plt.figure(figsize=(7, 4))
        sns.histplot(df["rate"].dropna(), bins=20)
        plt.title("Distribution of restaurant ratings")
        charts.append(("Ratings distribution", save("ratings")))
        facts["Average rating"] = f"{df['rate'].mean():.2f}"

    if {"location", "rate"} <= set(df.columns):
        g = df.groupby("location")["rate"].agg(["mean", "count"])
        top = g[g["count"] >= 20].nlargest(10, "mean")
        if len(top):
            plt.figure(figsize=(7, 4.5))
            top["mean"].sort_values().plot(kind="barh")
            plt.title("Top 10 areas by average rating (20+ restaurants)")
            plt.xlabel("Average rating")
            charts.append(("Top areas by rating", save("top_areas")))

    if "cuisines" in df.columns:
        c = (df["cuisines"].dropna().astype(str).str.split(",").explode()
             .str.strip().value_counts().head(10))
        plt.figure(figsize=(7, 4.5))
        c.sort_values().plot(kind="barh")
        plt.title("10 most common cuisines")
        charts.append(("Popular cuisines", save("cuisines")))

    if {"online_order", "rate"} <= set(df.columns):
        plt.figure(figsize=(6, 4))
        sub = df[["online_order", "rate"]].dropna()
        sns.boxplot(data=sub, x="online_order", y="rate", order=["Yes", "No"])
        plt.title("Rating by online ordering availability")
        charts.append(("Online ordering vs rating", save("online_order")))
        m = df.groupby("online_order")["rate"].mean().round(2).to_dict()
        facts["Avg rating by online order"] = str(m)

    if {"cost", "rate"} <= set(df.columns):
        s = df[["cost", "rate"]].dropna()
        s = s[s["cost"] < s["cost"].quantile(0.99)]
        if len(s) > 10:
            plt.figure(figsize=(7, 4.5))
            sns.scatterplot(data=s.sample(min(len(s), 5000), random_state=1),
                            x="cost", y="rate", alpha=0.3)
            plt.title("Cost for two vs rating")
            charts.append(("Price vs rating", save("cost_vs_rating")))
            facts["Cost-rating correlation"] = f"{s['cost'].corr(s['rate']):.2f}"

    if "book_table" in df.columns and "rate" in df.columns:
        m = df.groupby("book_table")["rate"].mean().round(2).to_dict()
        facts["Avg rating by table booking"] = str(m)

    return charts, facts


def write_report(df, charts, facts):
    rows = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in facts.items())
    imgs = "".join(f"<h2>{t}</h2><img src='{f}' style='max-width:100%'>" for t, f in charts)
    html = f"""<!doctype html><html><head><meta charset='utf-8'>
<title>Zomato Analysis Report</title>
<style>body{{font-family:Arial,sans-serif;max-width:860px;margin:2rem auto;padding:0 1rem}}
td{{padding:4px 12px;border-bottom:1px solid #ddd}}</style></head><body>
<h1>Zomato Restaurant Analysis</h1>
<p>Restaurants analysed: <b>{len(df):,}</b> &middot; Updated: {pd.Timestamp.now():%Y-%m-%d %H:%M} UTC</p>
<table>{rows}</table>{imgs}</body></html>"""
    with open(f"{OUT}/index.html", "w", encoding="utf-8") as f:
        f.write(html)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    path = find_data()
    df = load_and_clean(path)
    print(f"Loaded {len(df):,} rows from {path}")
    charts, facts = make_charts(df)
    write_report(df, charts, facts)
    print(f"Done: {len(charts)} charts -> {OUT}/index.html")
