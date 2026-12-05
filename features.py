import numpy as np, pandas as pd
from items import ITEM_NAMES, DIET
FEATURES = ["item_code","is_veg","dow","is_weekend","is_exam","is_holiday","is_event",
            "temp_c","temp_dev","rain_mm","lag1","lag7","roll7","roll14"]
BASE = ["date","item","units","is_exam","is_holiday","is_event","temp_c","rain_mm"]
CODE = {n: i for i, n in enumerate(ITEM_NAMES)}

def build_features(df):
    df = df.sort_values(["item", "date"]).copy(); df["date"] = pd.to_datetime(df["date"])
    df["item_code"] = df["item"].map(CODE); df["is_veg"] = (df["item"].map(DIET) == "Veg").astype(int)
    df["dow"] = df["date"].dt.dayofweek; df["is_weekend"] = (df["dow"] >= 5).astype(int); df["month"] = df["date"].dt.month
    g = df.groupby("item")["units"]
    df["lag1"], df["lag7"] = g.shift(1), g.shift(7)
    df["roll7"] = g.transform(lambda s: s.shift(1).rolling(7).mean())
    df["roll14"] = g.transform(lambda s: s.shift(1).rolling(14).mean())
    df["temp_dev"] = df["temp_c"] - df.groupby("item")["temp_c"].transform(lambda s: s.shift(1).rolling(7).mean())   # today vs past week
    return df

def forecast_rows(hist, date, ctx):
    """Feature rows (one per menu item) for `date`. If `date` is more than 1 day after the history,
    the gap days are filled with 'same weekday last week' so the lags stay aligned."""
    date = pd.Timestamp(date)
    h = hist[hist["date"] >= date - pd.Timedelta(days=40)][BASE]
    for d in pd.date_range(h["date"].max() + pd.Timedelta(days=1), date - pd.Timedelta(days=1)):
        h = pd.concat([h, h[h["date"] == d - pd.Timedelta(days=7)].assign(date=d)], ignore_index=True)
    new = pd.DataFrame({"date": date, "item": ITEM_NAMES, "units": np.nan, **ctx})
    f = build_features(pd.concat([h, new], ignore_index=True))
    return f[f["date"] == date].sort_values("item_code")
