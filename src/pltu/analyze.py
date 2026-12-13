"""Model heat rate per unit, deteksi anomali, dan angka insight."""

import json

import matplotlib
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from pltu import settings, warehouse

matplotlib.use("Agg")
import matplotlib.pyplot as plt

TRAIN_END = "2025-10-01"  # latih Jan-Sep, uji Okt-Des
K = 3.0  # ambang anomali: K x simpangan robust
EXPECTED_MONTHS = 12


def design(frame: pd.DataFrame) -> np.ndarray:
    return np.column_stack([frame["load_frac"], 1 / frame["load_frac"]])


def fit_unit(hours: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """hours: jam NORMAL milik satu unit. Kembalikan jam yang sudah diberi skor + metrik."""
    clean = hours[~hours["is_substitute"]]
    train = clean[clean["hour_ts"] < TRAIN_END]
    test = clean[clean["hour_ts"] >= TRAIN_END]
    if len(train) < 100 or len(test) < 100:
        raise ValueError(f"Data kurang: latih {len(train)}, uji {len(test)} jam")
    model = LinearRegression().fit(design(train), train["heat_rate"])
    baseline = train["heat_rate"].median()
    residual_train = train["heat_rate"] - model.predict(design(train))
    center = residual_train.median()
    sigma = 1.4826 * (residual_train - center).abs().median()  # MAD: tahan outlier
    scored = hours.copy()
    scored["expected_heat_rate"] = model.predict(design(scored))
    scored["residual"] = scored["heat_rate"] - scored["expected_heat_rate"]
    scored["is_anomaly"] = scored["residual"] > center + K * sigma  # hanya yang boros
    metrics = {
        "train_hours": len(train),
        "test_hours": len(test),
        "mae_model": float((test["heat_rate"] - model.predict(design(test))).abs().mean()),
        "mae_baseline": float((test["heat_rate"] - baseline).abs().mean()),
        "threshold": float(center + K * sigma),
    }
    return scored, metrics


def simple_rule(rate: pd.Series) -> pd.Series:
    """Aturan sederhana: heat rate > median + K x simpangan robust."""
    sigma = 1.4826 * (rate - rate.median()).abs().median()
    return rate > rate.median() + K * sigma


def cleaning_impact(hours: pd.DataFrame) -> dict:
    """Aturan yang SAMA pada data tanpa dan dengan pemisahan tahap operasi."""
    ran = hours[(hours["gross_load"] > 0) & (hours["heat_input"] > 0)]
    flagged = simple_rule(ran["heat_input"] / ran["gross_load"])
    normal = hours[hours["operating_stage"] == "NORMAL"]
    not_normal = ran.loc[flagged, "operating_stage"] != "NORMAL"
    return {
        "simple_flags_all_hours": int(flagged.sum()),
        "simple_flags_normal_hours": int(simple_rule(normal["heat_rate"]).sum()),
        "share_of_all_flags_that_are_transition": float(not_normal.mean()) if flagged.any() else 0,
    }


def run(require_all_months: bool = True) -> dict | None:
    con = warehouse.connect()
    try:
        months = con.execute("SELECT COUNT(DISTINCT month) FROM fact_unit_hour").fetchone()[0]
        if require_all_months and months < EXPECTED_MONTHS:
            return None
        data = con.execute("SELECT * FROM fact_unit_hour ORDER BY unit_key, hour_ts").df()
        out = settings.reports_dir()
        out.mkdir(parents=True, exist_ok=True)
        summary, scored_all = {}, []
        for unit, hours in data.groupby("unit_key"):
            previous = hours["gross_load"].shift()
            hours = hours.assign(ramp=(hours["gross_load"] - previous).abs())
            normal = hours[hours["operating_stage"] == "NORMAL"]
            scored, metrics = fit_unit(normal)
            scored_all.append(scored)
            bad = scored[scored["is_anomaly"]]
            extra_heat = bad["residual"] * bad["gross_load"]  # mmBtu di atas ekspektasi
            co2_factor = bad["co2_mass"] / bad["heat_input"]  # short ton per mmBtu
            high_ramp = scored["ramp"] > scored["ramp"].quantile(0.90)
            summary[unit] = metrics | cleaning_impact(hours) | {
                "normal_hours": len(scored),
                "anomaly_hours": len(bad),
                "extra_heat_mmbtu": float(extra_heat.sum()),
                "extra_co2_short_tons": float((extra_heat * co2_factor).sum()),
                "substitute_share_anomaly": float(bad["is_substitute"].mean()) if len(bad) else 0,
                "substitute_share_all": float(scored["is_substitute"].mean()),
                "high_ramp_share_anomaly":
                    float(high_ramp[scored["is_anomaly"]].mean()) if len(bad) else 0,
                "high_ramp_share_all": float(high_ramp.mean()),
            }
            plot_unit(unit, scored, out)
        result = pd.concat(scored_all)
        anomalies = result[result["is_anomaly"]].sort_values("residual", ascending=False)
        anomalies.to_csv(out / "anomalies.csv", index=False)
        (out / "metrics.json").write_text(json.dumps(summary, indent=2))
        con.register("anomaly_frame", anomalies)
        con.execute("CREATE OR REPLACE TABLE fact_anomaly AS SELECT * FROM anomaly_frame")
        return summary
    finally:
        con.close()


def plot_unit(unit: str, scored: pd.DataFrame, out) -> None:
    fig, ax = plt.subplots(figsize=(8, 5))
    ok, bad = scored[~scored["is_anomaly"]], scored[scored["is_anomaly"]]
    ax.scatter(ok["load_frac"], ok["heat_rate"], s=4, alpha=0.3, label="normal")
    ax.scatter(bad["load_frac"], bad["heat_rate"], s=8, color="crimson", label="anomali")
    curve = scored.sort_values("load_frac")
    ax.plot(curve["load_frac"], curve["expected_heat_rate"], color="black", label="ekspektasi")
    ax.set(title=f"Unit {unit}", xlabel="beban (fraksi P99)", ylabel="heat rate (mmBtu/MWh)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out / f"heat_rate_{unit}.png", dpi=120)
    plt.close(fig)
