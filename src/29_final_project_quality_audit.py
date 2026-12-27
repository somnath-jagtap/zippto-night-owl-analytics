
import json
from pathlib import Path

import pandas as pd


# ============================================================
# ZIPPTO NIGHT OWL ANALYTICS
# SCRIPT 29: FINAL PROJECT QUALITY AUDIT
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
PROCESSED_DIR = DATA_DIR / "processed"
OUTPUT_DIR = BASE_DIR / "outputs"

AUDIT_DIR = OUTPUT_DIR / "final_project_audit"
AUDIT_DIR.mkdir(parents=True, exist_ok=True)


# ------------------------------------------------------------
# 1. EXPECTED PROJECT FILES
# ------------------------------------------------------------

EXPECTED_FILES = [
    "data/processed/orders_cleaned.csv",
    "data/processed/customers_cleaned.csv",
    "data/processed/stores_cleaned.csv",
    "data/processed/riders_cleaned.csv",
    "data/processed/experiment_assignment_cleaned.csv",
    "data/processed/cost_rider_by_hour_cleaned.csv",

    "outputs/business_kpis/overall_business_kpi_summary.json",
    "outputs/delivery_performance/delivery_performance_summary.json",
    "outputs/customer_analysis/customer_analysis_summary.json",

    "outputs/ab_experiment/ab_experiment_summary.json",
    "outputs/experiment_unit_economics/experiment_unit_economics_summary.json",
    "outputs/experiment_economic_significance/economic_significance_summary.json",
    "outputs/experiment_pretest_balance/pre_experiment_balance_summary.json",

    "outputs/experiment_adjusted_analysis/adjusted_experiment_effects.csv",
    "outputs/experiment_final_decision/final_experiment_decision_summary.json",
    "outputs/experiment_final_decision/final_experiment_decision_table.csv",
]

EXPECTED_VISUALIZATIONS = [
    "outputs/eda",
    "outputs/business_kpi_visualizations",
    "outputs/delivery_performance_visualizations",
    "outputs/customer_visualizations",
    "outputs/ab_experiment_visualizations",
    "outputs/experiment_final_visualizations",
]


def check_file(relative_path):

    path = BASE_DIR / relative_path

    if not path.exists():
        return {
            "file": relative_path,
            "status": "MISSING",
            "size_bytes": 0,
        }

    if not path.is_file():
        return {
            "file": relative_path,
            "status": "NOT_A_FILE",
            "size_bytes": 0,
        }

    size = path.stat().st_size

    return {
        "file": relative_path,
        "status": "OK" if size > 0 else "EMPTY",
        "size_bytes": size,
    }


def main():

    print("=" * 70)
    print("ZIPPTO NIGHT OWL ANALYTICS")
    print("FINAL PROJECT QUALITY AUDIT")
    print("=" * 70)

    # --------------------------------------------------------
    # 2. CHECK PROJECT DIRECTORIES
    # --------------------------------------------------------

    print("\n1. CHECKING PROJECT DIRECTORIES")

    directories = [
        DATA_DIR,
        PROCESSED_DIR,
        OUTPUT_DIR,
        AUDIT_DIR,
    ]

    for directory in directories:
        status = "FOUND" if directory.exists() else "MISSING"
        print(f"{directory.relative_to(BASE_DIR)}: {status}")

    # --------------------------------------------------------
    # 3. CHECK PROCESSED DATASETS
    # --------------------------------------------------------

    print("\n2. CHECKING PROCESSED DATASETS")

    dataset_results = []

    for filename in EXPECTED_FILES[:6]:
        result = check_file(filename)
        dataset_results.append(result)

        print(
            f"{result['status']:8} | "
            f"{result['file']} | "
            f"{result['size_bytes']:,} bytes"
        )

    # --------------------------------------------------------
    # 4. CHECK ANALYSIS REPORTS
    # --------------------------------------------------------

    print("\n3. CHECKING ANALYSIS REPORTS")

    report_results = []

    for filename in EXPECTED_FILES[6:]:
        result = check_file(filename)
        report_results.append(result)

        print(
            f"{result['status']:8} | "
            f"{result['file']} | "
            f"{result['size_bytes']:,} bytes"
        )

    # --------------------------------------------------------
    # 5. CHECK VISUALIZATION FOLDERS
    # --------------------------------------------------------

    print("\n4. CHECKING VISUALIZATION FOLDERS")

    visualization_results = []

    for relative_path in EXPECTED_VISUALIZATIONS:

        folder = BASE_DIR / relative_path

        if not folder.exists():
            result = {
                "folder": relative_path,
                "status": "MISSING",
                "chart_count": 0,
            }

        else:
            charts = list(folder.glob("*.png"))

            result = {
                "folder": relative_path,
                "status": "OK" if charts else "EMPTY",
                "chart_count": len(charts),
            }

        visualization_results.append(result)

        print(
            f"{result['status']:8} | "
            f"{result['folder']} | "
            f"Charts: {result['chart_count']}"
        )

    # --------------------------------------------------------
    # 6. VALIDATE FINAL EXPERIMENT CHARTS
    # --------------------------------------------------------

    print("\n5. VALIDATING FINAL EXPERIMENT VISUALIZATIONS")

    final_chart_folder = (
        OUTPUT_DIR / "experiment_final_visualizations"
    )

    expected_charts = [
        "01_positive_experiment_impact.png",
        "02_unit_economics_impact.png",
        "03_adjusted_effect_confidence_intervals.png",
        "04_conversion_rate_comparison.png",
        "05_holm_significance.png",
        "06_pre_experiment_balance.png",
        "07_final_experiment_dashboard.png",
    ]

    final_chart_results = []

    for chart in expected_charts:

        path = final_chart_folder / chart

        status = (
            "OK"
            if path.exists() and path.stat().st_size > 0
            else "MISSING_OR_EMPTY"
        )

        final_chart_results.append({
            "chart": chart,
            "status": status,
        })

        print(f"{status:18} | {chart}")

    # --------------------------------------------------------
    # 7. CHECK CSV READABILITY
    # --------------------------------------------------------

    print("\n6. CHECKING CSV READABILITY")

    csv_results = []

    csv_paths = [
        BASE_DIR / item
        for item in EXPECTED_FILES
        if item.endswith(".csv")
    ]

    for path in csv_paths:

        try:
            df = pd.read_csv(path)

            result = {
                "file": str(path.relative_to(BASE_DIR)),
                "status": "READABLE",
                "rows": len(df),
                "columns": len(df.columns),
            }

        except Exception as error:

            result = {
                "file": str(path.relative_to(BASE_DIR)),
                "status": "ERROR",
                "rows": 0,
                "columns": 0,
                "error": str(error),
            }

        csv_results.append(result)

        print(
            f"{result['status']:10} | "
            f"{result['file']} | "
            f"Rows: {result['rows']:,} | "
            f"Columns: {result['columns']}"
        )

    # --------------------------------------------------------
    # 8. CALCULATE AUDIT SUMMARY
    # --------------------------------------------------------

    print("\n7. CALCULATING FINAL AUDIT SUMMARY")

    all_file_results = dataset_results + report_results

    total_files = len(all_file_results)

    valid_files = sum(
        result["status"] == "OK"
        for result in all_file_results
    )

    missing_files = sum(
        result["status"] == "MISSING"
        for result in all_file_results
    )

    empty_files = sum(
        result["status"] == "EMPTY"
        for result in all_file_results
    )

    valid_csvs = sum(
        result["status"] == "READABLE"
        for result in csv_results
    )

    valid_visualization_folders = sum(
        result["status"] == "OK"
        for result in visualization_results
    )

    valid_final_charts = sum(
        result["status"] == "OK"
        for result in final_chart_results
    )

    issues = []

    for result in all_file_results:
        if result["status"] != "OK":
            issues.append(result["file"])

    for result in visualization_results:
        if result["status"] != "OK":
            issues.append(result["folder"])

    for result in final_chart_results:
        if result["status"] != "OK":
            issues.append(result["chart"])

    for result in csv_results:
        if result["status"] != "READABLE":
            issues.append(result["file"])

    overall_status = (
        "PASSED"
        if not issues
        else "NEEDS_ATTENTION"
    )

    summary = {
        "project": "ZippTo Night Owl Analytics",
        "audit_status": overall_status,
        "expected_files": total_files,
        "valid_files": valid_files,
        "missing_files": missing_files,
        "empty_files": empty_files,
        "readable_csv_files": valid_csvs,
        "visualization_folders_found": valid_visualization_folders,
        "expected_visualization_folders": len(
            EXPECTED_VISUALIZATIONS
        ),
        "final_experiment_charts_found": valid_final_charts,
        "expected_final_experiment_charts": len(
            expected_charts
        ),
        "issues": issues,
    }

    # --------------------------------------------------------
    # 9. SAVE AUDIT REPORTS
    # --------------------------------------------------------

    print("\n8. SAVING AUDIT REPORTS")

    pd.DataFrame(dataset_results).to_csv(
        AUDIT_DIR / "dataset_audit.csv",
        index=False
    )

    pd.DataFrame(report_results).to_csv(
        AUDIT_DIR / "report_audit.csv",
        index=False
    )

    pd.DataFrame(visualization_results).to_csv(
        AUDIT_DIR / "visualization_audit.csv",
        index=False
    )

    pd.DataFrame(final_chart_results).to_csv(
        AUDIT_DIR / "final_chart_audit.csv",
        index=False
    )

    pd.DataFrame(csv_results).to_csv(
        AUDIT_DIR / "csv_readability_audit.csv",
        index=False
    )

    with open(
        AUDIT_DIR / "final_project_audit_summary.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(summary, file, indent=4)

    # --------------------------------------------------------
    # 10. FINAL RESULT
    # --------------------------------------------------------

    print("\n9. FINAL PROJECT AUDIT SUMMARY")

    print("Project:", summary["project"])
    print("Audit status:", summary["audit_status"])
    print("Expected files:", total_files)
    print("Valid files:", valid_files)
    print("Missing files:", missing_files)
    print("Empty files:", empty_files)
    print("Readable CSV files:", valid_csvs)

    print(
        "Visualization folders:",
        f"{valid_visualization_folders}/"
        f"{len(EXPECTED_VISUALIZATIONS)}"
    )

    print(
        "Final experiment charts:",
        f"{valid_final_charts}/{len(expected_charts)}"
    )

    if issues:
        print("\nISSUES REQUIRING ATTENTION")

        for issue in issues:
            print("-", issue)

    else:
        print("\nAll expected project files passed the audit.")

    print("\nAudit reports saved in:")
    print(AUDIT_DIR)

    print("\n" + "=" * 70)
    print("FINAL PROJECT QUALITY AUDIT COMPLETED")
    print("=" * 70)


if __name__ == "__main__":
    main()
