
import json
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np


# ============================================================
# ZIPPTO NIGHT OWL ANALYTICS
# SCRIPT 28: FINAL EXPERIMENT VISUALIZATIONS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_DIR = BASE_DIR / "outputs" / "experiment_final_decision"
OUTPUT_DIR = BASE_DIR / "outputs" / "experiment_final_visualizations"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def load_csv(filename):
    path = INPUT_DIR / filename

    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    return pd.read_csv(path)


def save_chart(filename):
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / filename, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"Saved: {filename}")


def main():

    print("=" * 70)
    print("ZIPPTO NIGHT OWL ANALYTICS")
    print("FINAL EXPERIMENT VISUALIZATIONS")
    print("=" * 70)

    # --------------------------------------------------------
    # 1. LOAD DATA
    # --------------------------------------------------------

    print("\n1. LOADING FINAL EXPERIMENT DATA")

    decision = load_csv("final_experiment_decision_table.csv")
    effects = load_csv("final_adjusted_economic_effects.csv")
    conversion = load_csv("final_conversion_test_results.csv")
    balance = load_csv("final_baseline_balance_results.csv")

    with open(
        INPUT_DIR / "final_experiment_decision_summary.json",
        "r",
        encoding="utf-8"
    ) as file:
        summary = json.load(file)

    print("Decision rows:", len(decision))
    print("Adjusted economic outcomes:", len(effects))
    print("Conversion tests:", len(conversion))
    print("Baseline balance tests:", len(balance))

    # --------------------------------------------------------
    # 2. VALIDATE DATA
    # --------------------------------------------------------

    print("\n2. VALIDATING DATA")

    required_effect_columns = [
        "outcome",
        "adjusted_treatment_effect",
        "confidence_interval_95_lower",
        "confidence_interval_95_upper",
        "holm_adjusted_p_value",
        "holm_significant_at_5_percent",
    ]

    for column in required_effect_columns:
        if column not in effects.columns:
            raise ValueError(f"Missing column: {column}")

    if effects["outcome"].duplicated().any():
        raise ValueError("Duplicate economic outcome names found.")

    print("All required columns validated.")

    # --------------------------------------------------------
    # 3. CHART 1: ORDER FREQUENCY AND GMV IMPACT
    # --------------------------------------------------------

    print("\n3. CREATING ORDER FREQUENCY AND GMV CHART")


    # --------------------------------------------------------
    # 3. CHART 1: ORDER FREQUENCY AND GMV IMPACT
    # --------------------------------------------------------

    print("\n3. CREATING ORDER FREQUENCY AND GMV CHART")

    positive_order = [
        "delivered_orders",
        "delivered_gmv"
    ]

    positive_metrics = (
        effects.set_index("outcome")
        .reindex(positive_order)
        .reset_index()
    )

    if positive_metrics["adjusted_treatment_effect"].isna().any():
        raise ValueError(
            "Could not find both delivered_orders and delivered_gmv."
        )

    labels = [
        "Delivered orders/customer",
        "Delivered GMV/customer"
    ]

    values = positive_metrics[
        "adjusted_treatment_effect"
    ].tolist()

    fig, ax = plt.subplots(figsize=(10, 6))

    bars = ax.bar(labels, values)

    ax.set_title(
        "Positive Impact of Free Delivery",
        fontsize=15,
        fontweight="bold"
    )

    ax.set_ylabel("Adjusted treatment effect")
    ax.axhline(0, linewidth=0.8)

    for bar, value in zip(bars, values):
        ax.annotate(
            f"{value:,.2f}",
            (
                bar.get_x() + bar.get_width() / 2,
                bar.get_height()
            ),
            ha="center",
            va="bottom",
            xytext=(0, 5),
            textcoords="offset points"
        )

    save_chart("01_positive_experiment_impact.png")

    # --------------------------------------------------------
    # 4. CHART 2: DELIVERY UNIT ECONOMICS
    # --------------------------------------------------------

    print("\n4. CREATING UNIT ECONOMICS CHART")

    unit_metrics = effects[
        effects["outcome"].isin([
            "recorded_delivery_fees",
            "estimated_rider_cost",
            "fee_minus_rider_cost",
        ])
    ].copy()

    unit_labels = [
        "Recorded delivery fees",
        "Estimated rider cost",
        "Fee minus rider cost",
    ]

    unit_order = [
        "recorded_delivery_fees",
        "estimated_rider_cost",
        "fee_minus_rider_cost",
    ]

    unit_metrics["sort_order"] = unit_metrics["outcome"].map(
        {name: i for i, name in enumerate(unit_order)}
    )

    unit_metrics = unit_metrics.sort_values("sort_order")

    unit_values = unit_metrics[
        "adjusted_treatment_effect"
    ].tolist()

    fig, ax = plt.subplots(figsize=(10, 6))

    bars = ax.bar(unit_labels, unit_values)

    ax.set_title(
        "Free Delivery: Unit Economics Impact",
        fontsize=15,
        fontweight="bold"
    )
    ax.set_ylabel("Adjusted effect per assigned customer (₹)")
    ax.axhline(0, linewidth=0.8)
    ax.tick_params(axis="x", rotation=10)

    for bar, value in zip(bars, unit_values):
        offset = 0.5 if value >= 0 else -0.5

        ax.text(
            bar.get_x() + bar.get_width() / 2,
            value + offset,
            f"₹{value:,.2f}",
            ha="center",
            va="bottom" if value >= 0 else "top"
        )

    save_chart("02_unit_economics_impact.png")

    # --------------------------------------------------------
    # 5. CHART 3: CONFIDENCE INTERVALS
    # --------------------------------------------------------

    print("\n5. CREATING CONFIDENCE INTERVAL CHART")

    plot_data = effects.copy()

    plot_data["label"] = plot_data["outcome"].map({
        "delivered_orders": "Delivered orders/customer",
        "delivered_gmv": "Delivered GMV/customer",
        "delivered_discounts": "Discounts/customer",
        "recorded_delivery_fees": "Recorded fees/customer",
        "estimated_rider_cost": "Estimated rider cost/customer",
        "fee_minus_rider_cost": "Fee minus rider cost/customer",
    })

    plot_data = plot_data.sort_values(
        "adjusted_treatment_effect"
    )

    x = plot_data["adjusted_treatment_effect"].to_numpy()

    lower = (
        x - plot_data[
            "confidence_interval_95_lower"
        ].to_numpy()
    )

    upper = (
        plot_data[
            "confidence_interval_95_upper"
        ].to_numpy() - x
    )

    fig, ax = plt.subplots(figsize=(11, 7))

    positions = np.arange(len(plot_data))

    ax.errorbar(
        x,
        positions,
        xerr=[lower, upper],
        fmt="o",
        capsize=5
    )

    ax.axvline(0, linestyle="--", linewidth=1)

    ax.set_yticks(positions)
    ax.set_yticklabels(plot_data["label"])
    ax.set_title(
        "Baseline-Adjusted Treatment Effects with 95% CI",
        fontsize=14,
        fontweight="bold"
    )
    ax.set_xlabel("Adjusted treatment effect")

    save_chart("03_adjusted_effect_confidence_intervals.png")

    # --------------------------------------------------------
    # 6. CHART 4: CONVERSION COMPARISON
    # --------------------------------------------------------

    print("\n6. CREATING CONVERSION COMPARISON")

    groups = load_csv(
        BASE_DIR / "outputs" / "ab_experiment"
        / "ab_group_performance_summary.csv"
    )

    fig, ax = plt.subplots(figsize=(8, 6))

    bars = ax.bar(
        groups["experiment_group"],
        groups["order_conversion_rate_pct"]
    )

    ax.set_title(
        "Order Conversion Rate: Control vs Free Delivery",
        fontsize=14,
        fontweight="bold"
    )
    ax.set_ylabel("Conversion rate (%)")

    for bar in bars:
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            f"{bar.get_height():.2f}%",
            ha="center",
            va="bottom"
        )

    save_chart("04_conversion_rate_comparison.png")

    # --------------------------------------------------------
    # 7. CHART 5: STATISTICAL SIGNIFICANCE
    # --------------------------------------------------------

    print("\n7. CREATING SIGNIFICANCE CHART")

    significance = effects.copy()

    significance["minus_log10_p"] = -np.log10(
        significance["holm_adjusted_p_value"].clip(
            lower=1e-300
        )
    )

    significance["label"] = significance["outcome"].map({
        "delivered_orders": "Delivered orders",
        "delivered_gmv": "Delivered GMV",
        "delivered_discounts": "Discounts",
        "recorded_delivery_fees": "Recorded fees",
        "estimated_rider_cost": "Rider cost",
        "fee_minus_rider_cost": "Fee minus rider cost",
    })

    fig, ax = plt.subplots(figsize=(10, 6))

    ax.barh(
        significance["label"],
        significance["minus_log10_p"]
    )

    ax.set_title(
        "Statistical Evidence After Holm Correction",
        fontsize=14,
        fontweight="bold"
    )
    ax.set_xlabel("-log10(Holm-adjusted p-value)")

    threshold = -np.log10(0.05)
    ax.axvline(
        threshold,
        linestyle="--",
        label="5% significance threshold"
    )
    ax.legend()

    save_chart("05_holm_significance.png")

    # --------------------------------------------------------
    # 8. CHART 6: BASELINE IMBALANCE
    # --------------------------------------------------------

    print("\n8. CREATING BASELINE BALANCE CHART")

    balance["holm_significant"] = (
        balance["holm_adjusted_p_value"] < 0.05
    )

    balance["label"] = balance["metric"].astype(str)

    balance["minus_log10_p"] = -np.log10(
        balance["holm_adjusted_p_value"].clip(
            lower=1e-300
        )
    )

    fig, ax = plt.subplots(figsize=(10, 6))

    ax.barh(
        balance["label"],
        balance["minus_log10_p"]
    )

    ax.axvline(
        threshold,
        linestyle="--",
        label="5% significance threshold"
    )

    ax.set_title(
        "Pre-Experiment Baseline Balance",
        fontsize=14,
        fontweight="bold"
    )
    ax.set_xlabel("-log10(Holm-adjusted p-value)")
    ax.legend()

    save_chart("06_pre_experiment_balance.png")

    # --------------------------------------------------------
    # 9. CHART 7: EXPERIMENT DECISION DASHBOARD
    # --------------------------------------------------------

    print("\n9. CREATING FINAL DECISION DASHBOARD")

    fig, ax = plt.subplots(figsize=(12, 7))
    ax.axis("off")

    dashboard_text = (
        "ZIPPTO FREE-DELIVERY EXPERIMENT\n\n"
        f"Assigned customers: {summary['assigned_customers']:,}\n\n"
        "POSITIVE EFFECTS\n"
        f"Delivered orders/customer: "
        f"+{summary['adjusted_delivered_orders_effect']:.3f}\n"
        f"Delivered GMV/customer: "
        f"+₹{summary['adjusted_delivered_gmv_effect']:.2f}\n\n"
        "UNIT ECONOMICS\n"
        f"Recorded fees/customer: "
        f"₹{summary['adjusted_recorded_delivery_fee_effect']:.2f}\n"
        f"Estimated rider cost/customer: "
        f"+₹{summary['adjusted_estimated_rider_cost_effect']:.2f}\n"
        f"Fee minus rider cost/customer: "
        f"₹{summary['adjusted_fee_minus_rider_cost_effect']:.2f}\n\n"
        "CONVERSION\n"
        "No statistically significant conversion improvement\n\n"
        "RECOMMENDATION\n"
        "Avoid universal rollout. Test targeted free delivery\n"
        "with verified contribution-margin measurement."
    )

    ax.text(
        0.5,
        0.5,
        dashboard_text,
        ha="center",
        va="center",
        fontsize=13,
        linespacing=1.5,
        bbox={"boxstyle": "round,pad=1", "fill": False}
    )

    save_chart("07_final_experiment_dashboard.png")

    # --------------------------------------------------------
    # 10. FINAL VALIDATION
    # --------------------------------------------------------

    print("\n10. FINAL VALIDATION")

    generated_charts = list(OUTPUT_DIR.glob("*.png"))

    print("Charts generated:", len(generated_charts))

    for chart in sorted(generated_charts):
        print("-", chart.name)

    if len(generated_charts) != 7:
        raise ValueError(
            f"Expected 7 charts, found {len(generated_charts)}"
        )

    print("\nOutput folder:")
    print(OUTPUT_DIR)

    print("\n" + "=" * 70)
    print("FINAL EXPERIMENT VISUALIZATIONS COMPLETED")
    print("=" * 70)


if __name__ == "__main__":
    main()
