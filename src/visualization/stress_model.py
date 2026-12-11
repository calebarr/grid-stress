"""The team's Grid Stress Index and next-day forecast, rebuilt from their analysis notebook so the figures can use them.

Method, from notebooks/Capstone_Project_Data_Analysis.ipynb (Dominion's zone, 2020-2024):
    Grid Stress Index (GSI), hourly: the average of three scores from 0 to 100. Each score is where that hour ranks among
        all 2020-2023 hours for demand (load_mw), power plant outages (forced_outages_mw_d0, a regional same-day forecast)
        and transmission congestion (abs_congestion_price_rt).
    A high-stress day: daily mean GSI above the level only the top 5% of 2020-2023 days reached.
    Next-day forecast: logistic regression on yesterday's GSI, demand, outages, congestion, heating and cooling need, the
        7-day mean GSI, month, weekday and a time trend ("baseline"), then the same plus beginning-of-year data center
        capacity ("extended"). Trained on 2020-2023, tested on 2024.

Reads the team's two merged tables (see paths.py) and writes small tables into data/interim/visualization/:
    stress_hourly_dom.csv.gz    hourly GSI and its three scores
    stress_daily_dom.csv        daily mean GSI, daily mean scores, the high-stress flag
    stress_explained.csv        share of the day-to-day variation in stress explained, without and with data center capacity
    stress_forecast_2024.csv    each 2024 day: was it high-stress, and the two models' probabilities
    stress_model_scores.csv     average precision and Brier score for each model, with a 95% range for average precision
Every number the notebook printed is checked on the way; a mismatch stops the run.

Usage, from the repo root (run before make_figures.py):
    python src/visualization/stress_model.py
"""
import sys

import numpy as np
import pandas as pd

import paths

OUT = paths.INTERIM
COMPONENTS = {"load_mw": "demand", "forced_outages_mw_d0": "outages", "abs_congestion_price_rt": "congestion"}
BASE_YEARS = 2023                      # scores and the threshold are set on 2020 through this year
TEST_YEAR = 2024
LAGS = ["mean_gsi", "mean_load_mw", "forced_outages_mw_d0", "mean_abs_congestion_price_rt", "hdd65_f", "cdd65_f"]


def percentile_score(values, reference):
    """Where each value ranks among the reference values, 0 to 100 (ties count half)."""
    reference = np.sort(reference.to_numpy())
    lower = np.searchsorted(reference, values, side="left")
    upper = np.searchsorted(reference, values, side="right")
    return 100 * (lower + upper) / (2 * len(reference))


def hourly_index(zone="DOM"):
    h = pd.read_csv(paths.need(paths.HOURLY), usecols=["timestamp_utc", "zone", *COMPONENTS])
    h = h[h["zone"] == zone].drop(columns="zone").dropna(subset=list(COMPONENTS))
    h["timestamp_utc"] = pd.to_datetime(h["timestamp_utc"], utc=True)
    h = h.sort_values("timestamp_utc").reset_index(drop=True)
    local = h["timestamp_utc"].dt.tz_convert("America/New_York").dt.tz_localize(None)
    h["time_ept"], h["date_ept"] = local, local.dt.normalize()
    reference = h[h["date_ept"].dt.year <= BASE_YEARS]
    for column, name in COMPONENTS.items():
        h[name] = percentile_score(h[column], reference[column])
    h["gsi"] = h[list(COMPONENTS.values())].mean(axis=1)
    return h


def daily_index(hourly):
    day = hourly.groupby("date_ept").agg(mean_gsi=("gsi", "mean"), max_gsi=("gsi", "max"), **{n: (n, "mean") for n in COMPONENTS.values()})
    d = pd.read_csv(paths.need(paths.DAILY), parse_dates=["date_ept"])
    d = d[d["zone"] == "DOM"].sort_values("date_ept").reset_index(drop=True)
    d = d.merge(day.reset_index(), on="date_ept", how="left", validate="one_to_one")
    threshold = d.loc[d["year"] <= BASE_YEARS, "mean_gsi"].quantile(0.95)
    d["high_stress"] = (d["mean_gsi"] > threshold).astype("Int64").where(d["mean_gsi"].notna())
    return d, float(threshold)


def explained(daily):
    """Share of the variation in daily stress explained by each set of controls, without and with data center capacity."""
    import statsmodels.formula.api as smf

    reg = daily.dropna(subset=["mean_gsi", "dc_capacity_mw_prior", "hdd65_f", "cdd65_f"]).copy()
    reg["dc_capacity_gw"] = reg["dc_capacity_mw_prior"] / 1000
    reg["month"], reg["day_of_week"] = reg["date_ept"].dt.month, reg["date_ept"].dt.dayofweek
    reg["time_trend"] = (reg["date_ept"] - reg["date_ept"].min()).dt.days / 365.25
    controls = [("Weather and calendar", "hdd65_f + cdd65_f + C(month) + C(day_of_week)"),
                ("Plus a time trend", "hdd65_f + cdd65_f + C(month) + C(day_of_week) + time_trend"),
                ("Plus electricity demand", "hdd65_f + cdd65_f + C(month) + C(day_of_week) + time_trend + mean_load_mw")]
    rows = []
    for name, formula in controls:
        fit = {with_dc: smf.ols(f"mean_gsi ~ {'dc_capacity_gw + ' if with_dc else ''}{formula}", data=reg)
               .fit(cov_type="HAC", cov_kwds={"maxlags": 30}) for with_dc in (False, True)}
        low, high = fit[True].conf_int().loc["dc_capacity_gw"]
        rows.append({"controls": name, "r2_without": fit[False].rsquared, "r2_with": fit[True].rsquared,
                     "coefficient": fit[True].params["dc_capacity_gw"], "ci_low": low, "ci_high": high})
    table = pd.DataFrame(rows)
    table.attrs["trend_correlation"] = float(reg["dc_capacity_gw"].corr(reg["time_trend"]))
    return table


def forecast(daily):
    """The 2024 test days with each model's probability of a high-stress day, and every model's scores."""
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import average_precision_score, brier_score_loss
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler

    p = daily.copy()
    for column in LAGS:
        p[f"{column}_lag1"] = p[column].shift(1)
    p["gsi_rolling7"] = p["mean_gsi"].shift(1).rolling(7).mean()
    p["month"], p["day_of_week"] = p["date_ept"].dt.month, p["date_ept"].dt.dayofweek
    p["time_trend"] = (p["date_ept"] - p["date_ept"].min()).dt.days / 365.25
    base = [f"{c}_lag1" for c in LAGS] + ["gsi_rolling7", "month", "day_of_week", "time_trend"]
    extended = base + ["dc_capacity_mw_prior"]
    p = p.dropna(subset=extended + ["high_stress"])
    train, test = p[p["date_ept"].dt.year < TEST_YEAR], p[p["date_ept"].dt.year == TEST_YEAR]
    y_train, y_test = train["high_stress"].astype(int), test["high_stress"].astype(int)

    def logistic(columns):
        model = Pipeline([("scaler", StandardScaler()), ("model", LogisticRegression(max_iter=1000))]).fit(train[columns], y_train)
        return model.predict_proba(test[columns])[:, 1]

    def forest(columns):
        model = RandomForestClassifier(n_estimators=500, max_depth=5, min_samples_leaf=10, max_features="sqrt", random_state=42, n_jobs=-1)
        return model.fit(train[columns], y_train).predict_proba(test[columns])[:, 1]

    probabilities = {"Reference": np.full(len(test), y_train.mean()), "LR baseline": logistic(base), "LR extended": logistic(extended),
                     "LR without weather": logistic([c for c in base if c not in ("hdd65_f_lag1", "cdd65_f_lag1")]),
                     "RF baseline": forest(base), "RF extended": forest(extended)}

    # A 95% range for average precision: redraw the test year's weeks with replacement (days within a week move together).
    rng = np.random.default_rng(0)
    week = test["date_ept"].dt.isocalendar().week.to_numpy()
    weeks, y = np.unique(week), y_test.to_numpy()
    draws = {name: [] for name in probabilities}
    gain = []
    for _ in range(2000):
        index = np.concatenate([np.where(week == w)[0] for w in rng.choice(weeks, size=len(weeks), replace=True)])
        if y[index].sum() == 0:
            continue
        for name, prob in probabilities.items():
            draws[name].append(average_precision_score(y[index], prob[index]))
        gain.append(draws["LR extended"][-1] - draws["LR baseline"][-1])
    scores = pd.DataFrame([{"model": name, "average_precision": average_precision_score(y_test, prob), "brier": brier_score_loss(y_test, prob),
                            "ap_low": np.percentile(draws[name], 2.5), "ap_high": np.percentile(draws[name], 97.5),
                            "caught_in_top": int(y[np.argsort(-prob, kind="stable")[:int(y.sum())]].sum())}
                           for name, prob in probabilities.items()])
    scores.attrs.update(gain_low=float(np.percentile(gain, 2.5)), gain_high=float(np.percentile(gain, 97.5)),
                        train_days=len(train), train_high=int(y_train.sum()), test_days=len(test), test_high=int(y_test.sum()),
                        capacity_in_test=sorted(float(v) for v in test["dc_capacity_mw_prior"].unique()))
    days = test[["date_ept", "high_stress", "mean_gsi"]].assign(p_baseline=probabilities["LR baseline"], p_extended=probabilities["LR extended"])
    return days.reset_index(drop=True), scores


def check(daily, threshold, table, scores):
    """Stop if anything differs from what the team's notebook printed."""
    by_year = daily.groupby("year").agg(mean=("mean_gsi", "mean"), days=("high_stress", "sum"))
    assert round(threshold, 2) == 76.0 and by_year["days"].astype(int).tolist() == [0, 10, 56, 7, 28], "stress days differ from the notebook"
    assert by_year["mean"].round(2).tolist() == [40.56, 48.09, 58.37, 53.02, 51.97], "yearly mean GSI differs from the notebook"
    r2 = table[["r2_without", "r2_with"]].round(4).to_numpy().tolist()
    assert r2 == [[0.3633, 0.4272], [0.4272, 0.4272], [0.5536, 0.5545]], f"R-squared differs from the notebook: {r2}"
    assert table["coefficient"].round(4).tolist() == [3.3785, 1.6850, -7.8656], "coefficients differ from the notebook"
    expected = {"Reference": (0.0782, 0.0729), "LR baseline": (0.5181, 0.0561), "LR extended": (0.5189, 0.0571),
                "LR without weather": (0.5437, 0.0526), "RF baseline": (0.4833, 0.0534), "RF extended": (0.4842, 0.0537)}
    for row in scores.itertuples():
        assert (round(row.average_precision, 4), round(row.brier, 4)) == expected[row.model], f"{row.model} differs from the notebook"


def load(name, **kwargs):
    """Read one of the small tables this script writes."""
    if not (OUT / name).exists():
        raise SystemExit(f"Missing {OUT / name}. Run src/visualization/stress_model.py first.")
    return pd.read_csv(OUT / name, **kwargs)


def main():
    hourly = hourly_index()
    daily, threshold = daily_index(hourly)
    table = explained(daily)
    days, scores = forecast(daily)
    check(daily, threshold, table, scores)
    OUT.mkdir(parents=True, exist_ok=True)

    hourly[["time_ept", "date_ept", "gsi", *COMPONENTS.values()]].to_csv(OUT / "stress_hourly_dom.csv.gz", index=False, float_format="%.3f")
    keep = ["date_ept", "year", "mean_gsi", "max_gsi", *COMPONENTS.values(), "high_stress", "mean_load_mw", "dc_capacity_mw_prior"]
    daily[keep].assign(threshold=threshold).to_csv(OUT / "stress_daily_dom.csv", index=False, float_format="%.4f")
    table.assign(trend_correlation=table.attrs["trend_correlation"]).to_csv(OUT / "stress_explained.csv", index=False, float_format="%.5f")
    days.to_csv(OUT / "stress_forecast_2024.csv", index=False, float_format="%.6f")
    extra = {k: (v if not isinstance(v, list) else v[0]) for k, v in scores.attrs.items()}
    scores.assign(**extra).to_csv(OUT / "stress_model_scores.csv", index=False, float_format="%.5f")

    pd.set_option("display.width", 220)
    print("every number matches the team's notebook")
    print("threshold", round(threshold, 2), "| by year:", daily.groupby("year")["high_stress"].sum().astype(int).to_dict())
    print("scores by year:\n", daily.groupby("year")[list(COMPONENTS.values())].mean().round(1).to_string())
    print(table.round(4).to_string(), "\ncapacity and time trend correlate at", round(table.attrs["trend_correlation"], 3))
    print(scores.round(4).to_string(), "\n", scores.attrs)
    hit = days[days["high_stress"] == 1]
    print("on the", len(hit), "high-stress days the baseline said: median", round(hit["p_baseline"].median(), 2), "| at or above 50%:", int((hit["p_baseline"] >= 0.5).sum()),
          "| days at or above 50% that were not high-stress:", int(((days["p_baseline"] >= 0.5) & (days["high_stress"] == 0)).sum()))
    july = days[days["date_ept"].dt.month == 7]
    print("July: high-stress", int(july["high_stress"].sum()), "| of those at or above 50%:", int(((july["p_baseline"] >= 0.5) & (july["high_stress"] == 1)).sum()))
    storm = hourly[(hourly["time_ept"] >= "2022-12-19") & (hourly["time_ept"] < "2022-12-30")]
    top = storm.loc[storm["gsi"].idxmax()]
    print("Winter Storm Elliott window: peak GSI", round(top["gsi"], 2), "at", top["time_ept"], "| daily means:",
          daily[(daily["date_ept"] >= "2022-12-19") & (daily["date_ept"] <= "2022-12-29")].set_index("date_ept")["mean_gsi"].round(1).to_dict())


if __name__ == "__main__":
    sys.exit(main())
