"""Category, merchant, weekday and festival analysis using net spend."""
import pandas as pd

from src import config

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def load_festivals(path=config.FESTIVAL_FILE):
    festivals = pd.read_csv(path, parse_dates=["start_date", "end_date"])
    if (festivals["end_date"] < festivals["start_date"]).any():
        raise ValueError("festivals.csv: an end_date is before its start_date")
    return festivals


def daily_spend(clean):
    """Net spend for every calendar day, including days with no transactions."""
    days = pd.date_range(clean["transaction_date"].min(), clean["transaction_date"].max())
    return clean.groupby("transaction_date")["signed_amount"].sum().reindex(days, fill_value=0)


def festival_comparison(clean, festivals):
    """Average DAILY spend, so long and short periods can be compared fairly."""
    daily = daily_spend(clean)
    in_any = pd.Series(False, index=daily.index)
    masks = {}
    for row in festivals.itertuples():
        mask = (daily.index >= row.start_date) & (daily.index <= row.end_date)
        # The same festival in two years is combined into one period.
        masks[row.festival] = masks.get(row.festival, False) | mask
        in_any |= mask
    masks["All festival days"] = in_any.to_numpy()
    masks["Non-festival days"] = ~in_any.to_numpy()

    rows = [{"period": name, "days": int(mask.sum()),
             "avg_daily_spend": round(daily[mask].mean(), 2)}
            for name, mask in masks.items() if mask.sum() > 0]
    result = pd.DataFrame(rows)
    baseline = daily[~in_any.to_numpy()].mean()
    result["vs_non_festival_pct"] = ((result["avg_daily_spend"] / baseline - 1) * 100).round(1) + 0.0   # + 0.0 turns -0.0 into 0.0
    return result


def analyse(clean, festivals):
    """Return a dictionary of summary tables."""
    daily = daily_spend(clean)
    weekday = daily.groupby(daily.index.day_name()).mean().reindex(WEEKDAYS).round(2)

    def totals(column):
        table = clean.groupby(column)["signed_amount"].sum()
        return table.sort_values(ascending=False).round(2).rename("net_spend").reset_index()

    return {
        "monthly_spend": clean.groupby("txn_month")["signed_amount"].sum()
                              .round(2).rename("net_spend").reset_index(),
        "category_spend": totals("category"),
        "merchant_spend": totals("merchant"),
        "category_by_month": clean.pivot_table(
            index="txn_month", columns="category", values="signed_amount",
            aggfunc="sum", fill_value=0).round(2).reset_index(),
        "weekday_avg_daily_spend": weekday.rename("avg_daily_spend")
                                          .rename_axis("weekday").reset_index(),
        "festival_comparison": festival_comparison(clean, festivals),
    }
