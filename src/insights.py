"""Write plain-English insights from the actual results (nothing is typed by hand)."""


def build_insights(tables, rfm, report):
    cat = tables["category_spend"]
    month = tables["monthly_spend"]
    week = tables["weekday_avg_daily_spend"]
    fest = tables["festival_comparison"].set_index("period")
    merchant = tables["merchant_spend"].iloc[0]
    total = cat["net_spend"].sum()
    top_cat = cat.iloc[0]
    best_month = month.loc[month["net_spend"].idxmax()]
    best_day = week.loc[week["avg_daily_spend"].idxmax()]
    worst_day = week.loc[week["avg_daily_spend"].idxmin()]
    counts = rfm["segment"].value_counts()
    champions = rfm[rfm["segment"] == "Champions"]
    share = champions["monetary"].sum() / rfm["monetary"].sum() * 100

    lines = [
        f"{report['rejected_rows']:,} of {report['raw_rows']:,} raw rows were rejected; "
        f"{report['clean_rows']:,} clean rows remain.",
        f"Total net spend is INR {total:,.0f}.",
        f"{top_cat['category']} is the largest category "
        f"({top_cat['net_spend'] / total * 100:.1f}% of net spend).",
        f"{merchant['merchant']} is the top merchant by net spend.",
        f"{best_month['txn_month']} is the highest-spending month "
        f"(INR {best_month['net_spend']:,.0f}).",
        f"{best_day['weekday']} has the highest average daily spend and "
        f"{worst_day['weekday']} the lowest.",
        f"Average daily spend on festival days is "
        f"{fest.loc['All festival days', 'vs_non_festival_pct']:+.1f}% "
        "compared with non-festival days.",
        f"Champions are {len(champions)} of {len(rfm)} customers and account for "
        f"{share:.1f}% of net spend.",
        f"{counts.get('At Risk', 0)} customers are At Risk.",
    ]
    return lines
