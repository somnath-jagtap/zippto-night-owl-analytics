
import json
from pathlib import Path

import pandas as pd


# ============================================================
# ZIPPTO NIGHT OWL ANALYTICS
# SCRIPT 27: FINAL EXPERIMENT DECISION ANALYSIS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

AB_DIR = BASE_DIR / "outputs" / "ab_experiment"
BALANCE_DIR = BASE_DIR / "outputs" / "experiment_pretest_balance"
ADJUSTED_DIR = BASE_DIR / "outputs" / "experiment_adjusted_analysis"

OUTPUT_DIR = BASE_DIR / "outputs" / "experiment_final_decision"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def load_csv(path):
    if not path.exists():
        raise FileNotFoundError(f"Required file not found: {path}")
    return pd.read_csv(path)


def load_json(path):
    if not path.exists():
        raise FileNotFoundError(f"Required file not found: {path}")
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def main():

    print("=" * 70)
    print("ZIPPTO NIGHT OWL ANALYTICS")
    print("FINAL EXPERIMENT DECISION ANALYSIS")
    print("=" * 70)

    # --------------------------------------------------------
    # 1. LOAD EXPERIMENT RESULTS
    # --------------------------------------------------------

    print("\n1. LOADING EXPERIMENT RESULTS")

    group_summary = load_csv(
        AB_DIR / "ab_group_performance_summary.csv"
    )

    conversion_tests = load_csv(
        AB_DIR / "ab_statistical_test_results.csv"
    )

    adjusted_effects = load_csv(
        ADJUSTED_DIR / "adjusted_experiment_effects.csv"
    )

    balance_tests = load_csv(
        BALANCE_DIR / "pre_experiment_balance_tests.csv"
    )

    print("All experiment result files loaded.")

    # --------------------------------------------------------
    # 2. VALIDATE GROUP SUMMARY
    # --------------------------------------------------------

    print("\n2. VALIDATING EXPERIMENT GROUPS")

    if len(group_summary) != 2:
        raise ValueError("Expected exactly two experiment groups.")

    required_group_columns = [
        "experiment_group",
        "assigned_customers",
        "order_conversion_rate_pct",
        "delivered_gmv_per_assigned_customer",
    ]

    missing = [
        col for col in required_group_columns
        if col not in group_summary.columns
    ]

    if missing:
        raise ValueError(
            f"Missing group summary columns: {missing}"
        )

    print(group_summary[required_group_columns].to_string(index=False))

    # --------------------------------------------------------
    # 3. EXTRACT CONVERSION SIGNIFICANCE
    # --------------------------------------------------------

    print("\n3. EXTRACTING CONVERSION TEST RESULTS")

    if not {"metric", "p_value"}.issubset(
        conversion_tests.columns
    ):
        raise ValueError(
            "Unexpected columns in conversion statistical test file."
        )

    conversion_results = conversion_tests.copy()

    conversion_results["significant_at_5_percent"] = (
        conversion_results["p_value"] < 0.05
    )

    # --------------------------------------------------------
    # 4. PREPARE ADJUSTED ECONOMIC RESULTS
    # --------------------------------------------------------

    print("\n4. PREPARING ADJUSTED ECONOMIC RESULTS")

    required_effect_columns = [
        "outcome",
        "adjusted_treatment_effect",
        "confidence_interval_95_lower",
        "confidence_interval_95_upper",
        "p_value",
        "holm_adjusted_p_value",
        "holm_significant_at_5_percent",
    ]

    missing = [
        col for col in required_effect_columns
        if col not in adjusted_effects.columns
    ]

    if missing:
        raise ValueError(
            f"Missing adjusted effect columns: {missing}"
        )

    adjusted_effects["business_interpretation"] = (
        adjusted_effects["outcome"].map({
            "delivered_orders":
                "Increase in delivered orders per assigned customer",

            "delivered_gmv":
                "Increase in delivered GMV per assigned customer",

            "delivered_discounts":
                "Increase in discounts per assigned customer",

            "recorded_delivery_fees":
                "Decrease in recorded delivery fees per assigned customer",

            "estimated_rider_cost":
                "Increase in estimated rider cost per assigned customer",

            "fee_minus_rider_cost":
                "More negative delivery-fee-minus-rider-cost per assigned customer",
        })
    )

    # --------------------------------------------------------
    # 5. PRE-EXPERIMENT BALANCE
    # --------------------------------------------------------

    print("\n5. CHECKING PRE-EXPERIMENT BALANCE")

    if not {
        "metric",
        "p_value",
        "holm_adjusted_p_value",
    }.issubset(balance_tests.columns):
        raise ValueError(
            "Unexpected columns in pre-experiment balance file."
        )

    balance_tests["holm_significant_at_5_percent"] = (
        balance_tests["holm_adjusted_p_value"] < 0.05
    )

    significant_imbalances = balance_tests[
        balance_tests["holm_significant_at_5_percent"]
    ]

    print(
        "Significant baseline differences after Holm correction:",
        len(significant_imbalances)
    )

    # --------------------------------------------------------
    # 6. CREATE DECISION SUMMARY
    # --------------------------------------------------------

    print("\n6. GENERATING BUSINESS DECISION")

    def get_effect(outcome):
        result = adjusted_effects[
            adjusted_effects["outcome"] == outcome
        ]

        if len(result) != 1:
            raise ValueError(
                f"Expected one adjusted result for {outcome}"
            )

        return result.iloc[0]

    order_effect = get_effect("delivered_orders")
    gmv_effect = get_effect("delivered_gmv")
    fee_effect = get_effect("recorded_delivery_fees")
    rider_effect = get_effect("estimated_rider_cost")
    margin_effect = get_effect("fee_minus_rider_cost")

    conversion_significant = bool(
        conversion_results["significant_at_5_percent"].any()
    )

    economic_effects_significant = bool(
        adjusted_effects[
            "holm_significant_at_5_percent"
        ].all()
    )

    decision_rows = [
        {
            "decision_area": "Delivered order frequency",
            "treatment_effect": order_effect[
                "adjusted_treatment_effect"
            ],
            "holm_p_value": order_effect[
                "holm_adjusted_p_value"
            ],
            "significant": bool(
                order_effect["holm_significant_at_5_percent"]
            ),
            "interpretation": "Positive order-frequency effect",
        },
        {
            "decision_area": "Delivered GMV",
            "treatment_effect": gmv_effect[
                "adjusted_treatment_effect"
            ],
            "holm_p_value": gmv_effect[
                "holm_adjusted_p_value"
            ],
            "significant": bool(
                gmv_effect["holm_significant_at_5_percent"]
            ),
            "interpretation": "Positive delivered GMV effect",
        },
        {
            "decision_area": "Recorded delivery fees",
            "treatment_effect": fee_effect[
                "adjusted_treatment_effect"
            ],
            "holm_p_value": fee_effect[
                "holm_adjusted_p_value"
            ],
            "significant": bool(
                fee_effect["holm_significant_at_5_percent"]
            ),
            "interpretation": "Lower recorded delivery fees",
        },
        {
            "decision_area": "Estimated rider cost",
            "treatment_effect": rider_effect[
                "adjusted_treatment_effect"
            ],
            "holm_p_value": rider_effect[
                "holm_adjusted_p_value"
            ],
            "significant": bool(
                rider_effect["holm_significant_at_5_percent"]
            ),
            "interpretation": "Higher estimated rider costs",
        },
        {
            "decision_area": "Fee minus rider cost",
            "treatment_effect": margin_effect[
                "adjusted_treatment_effect"
            ],
            "holm_p_value": margin_effect[
                "holm_adjusted_p_value"
            ],
            "significant": bool(
                margin_effect["holm_significant_at_5_percent"]
            ),
            "interpretation": "More negative unit economics",
        },
    ]

    decision_df = pd.DataFrame(decision_rows)

    # --------------------------------------------------------
    # 7. BUSINESS RECOMMENDATION
    # --------------------------------------------------------

    print("\n7. BUSINESS RECOMMENDATION")

    recommendation = (
        "Do not roll out free delivery universally based on the "
        "current evidence. The treatment is associated with higher "
        "delivered order frequency and delivered GMV, but also lower "
        "recorded delivery fees and higher estimated rider costs. "
        "Conduct a targeted, cost-controlled follow-up experiment "
        "before making a rollout decision."
    )

    print(recommendation)

    # --------------------------------------------------------
    # 8. SAVE OUTPUTS
    # --------------------------------------------------------

    print("\n8. SAVING FINAL REPORTS")

    decision_df.to_csv(
        OUTPUT_DIR / "final_experiment_decision_table.csv",
        index=False
    )

    adjusted_effects.to_csv(
        OUTPUT_DIR / "final_adjusted_economic_effects.csv",
        index=False
    )

    balance_tests.to_csv(
        OUTPUT_DIR / "final_baseline_balance_results.csv",
        index=False
    )

    conversion_results.to_csv(
        OUTPUT_DIR / "final_conversion_test_results.csv",
        index=False
    )

    summary = {
        "experiment": "Free Delivery Experiment",
        "assigned_customers": int(
            group_summary["assigned_customers"].sum()
        ),
        "experiment_groups": group_summary[
            "experiment_group"
        ].astype(str).tolist(),
        "conversion_improvement_statistically_significant":
            conversion_significant,
        "all_adjusted_economic_effects_significant":
            economic_effects_significant,
        "significant_baseline_imbalances": (
            significant_imbalances["metric"].astype(str).tolist()
        ),
        "adjusted_delivered_orders_effect": float(
            order_effect["adjusted_treatment_effect"]
        ),
        "adjusted_delivered_gmv_effect": float(
            gmv_effect["adjusted_treatment_effect"]
        ),
        "adjusted_recorded_delivery_fee_effect": float(
            fee_effect["adjusted_treatment_effect"]
        ),
        "adjusted_estimated_rider_cost_effect": float(
            rider_effect["adjusted_treatment_effect"]
        ),
        "adjusted_fee_minus_rider_cost_effect": float(
            margin_effect["adjusted_treatment_effect"]
        ),
        "recommendation": recommendation,
        "limitations": [
            "Recorded delivery fees are not verified cash collections.",
            "Rider costs are estimated from hourly cost data.",
            "Fee minus rider cost is not total profit.",
            "Random assignment procedure should be verified.",
            "Baseline prior-order participation showed an imbalance.",
            "Conversion tests and adjusted economic tests use different methods."
        ],
    }

    with open(
        OUTPUT_DIR / "final_experiment_decision_summary.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(summary, file, indent=4)

    # --------------------------------------------------------
    # 9. FINAL DISPLAY
    # --------------------------------------------------------

    print("\n9. FINAL DECISION TABLE")

    print(
        decision_df.to_string(
            index=False,
            float_format=lambda value: f"{value:,.6f}"
        )
    )

    print("\nOUTPUT FILES")

    for file_path in sorted(OUTPUT_DIR.iterdir()):
        if file_path.is_file():
            print("-", file_path.name)

    print("\nOutput folder:")
    print(OUTPUT_DIR)

    print("\n" + "=" * 70)
    print("FINAL EXPERIMENT DECISION ANALYSIS COMPLETED")
    print("=" * 70)


if __name__ == "__main__":
    main()
