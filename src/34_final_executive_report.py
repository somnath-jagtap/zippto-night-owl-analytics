
from pathlib import Path
from datetime import datetime

import pandas as pd

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    KeepTogether
)

# ============================================================
# ZIPPTO NIGHT OWL ANALYTICS
# SCRIPT 34 - FINAL EXECUTIVE REPORT
# ============================================================

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "outputs" / "final_report"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

PDF_PATH = OUTPUT_DIR / "ZippTo_Night_Owl_Analytics_Final_Report.pdf"

ANALYSIS_DIR = ROOT / "outputs" / "final_business_analysis"

print("=" * 75)
print("ZIPPTO NIGHT OWL ANALYTICS")
print("SCRIPT 34 - FINAL EXECUTIVE REPORT")
print("=" * 75)

# ------------------------------------------------------------
# 1. VERIFY PREVIOUS ANALYSIS OUTPUTS
# ------------------------------------------------------------

required_files = [
    "business_answers.csv",
    "city_net_gmv.csv",
    "city_night_contribution_margin.csv",
    "night_day_performance.csv",
    "night_day_contribution_margin.csv",
    "night_day_refund_rate.csv",
]

print("\n1. VERIFYING ANALYSIS FILES")

for filename in required_files:
    file_path = ANALYSIS_DIR / filename

    if file_path.exists():
        print(f"FOUND: {filename}")
    else:
        print(f"WARNING: {filename} not found")

answers_file = ANALYSIS_DIR / "business_answers.csv"

if not answers_file.exists():
    raise FileNotFoundError(
        "business_answers.csv is missing. Run Script 32 first."
    )

answers_df = pd.read_csv(answers_file)

print(f"\nBusiness answer records loaded: {len(answers_df)}")

# ------------------------------------------------------------
# 2. REPORT CONTENT
# ------------------------------------------------------------

story = []

styles = getSampleStyleSheet()

title_style = ParagraphStyle(
    "ReportTitle",
    parent=styles["Title"],
    fontName="Helvetica-Bold",
    fontSize=25,
    leading=32,
    alignment=TA_CENTER,
    textColor=colors.HexColor("#17365D"),
    spaceAfter=15
)

subtitle_style = ParagraphStyle(
    "Subtitle",
    parent=styles["Normal"],
    fontSize=12,
    leading=18,
    alignment=TA_CENTER,
    textColor=colors.HexColor("#526579")
)

heading_style = ParagraphStyle(
    "SectionHeading",
    parent=styles["Heading1"],
    fontSize=17,
    leading=22,
    textColor=colors.HexColor("#17365D"),
    spaceBefore=12,
    spaceAfter=10
)

subheading_style = ParagraphStyle(
    "SubHeading",
    parent=styles["Heading2"],
    fontSize=12,
    leading=16,
    textColor=colors.HexColor("#24527A"),
    spaceBefore=8,
    spaceAfter=5
)

body_style = ParagraphStyle(
    "ReportBody",
    parent=styles["BodyText"],
    fontSize=9.5,
    leading=14,
    alignment=TA_LEFT,
    spaceAfter=7
)

small_style = ParagraphStyle(
    "SmallText",
    parent=styles["BodyText"],
    fontSize=8,
    leading=11
)

center_style = ParagraphStyle(
    "CenterText",
    parent=styles["BodyText"],
    alignment=TA_CENTER,
    fontSize=10,
    leading=15
)


def add_paragraph(text, style=body_style):
    story.append(Paragraph(text, style))
    story.append(Spacer(1, 4))


def add_table(data, widths=None):
    converted = []

    for row_index, row in enumerate(data):
        converted_row = []

        for value in row:
            if isinstance(value, Paragraph):
                converted_row.append(value)
            else:
                converted_row.append(
                    Paragraph(str(value), small_style)
                )

        converted.append(converted_row)

    table = Table(
        converted,
        colWidths=widths,
        repeatRows=1,
        hAlign="LEFT"
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0),
         colors.HexColor("#17365D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.4,
         colors.HexColor("#C7D1DC")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#F1F5F9")]),
    ]))

    story.append(table)
    story.append(Spacer(1, 12))


def money(value):
    return f"Rs. {value:,.2f}"


# ------------------------------------------------------------
# 3. COVER PAGE
# ------------------------------------------------------------

story.append(Spacer(1, 45 * mm))

story.append(Paragraph(
    "ZIPPTO NIGHT OWL ANALYTICS",
    title_style
))

story.append(Paragraph(
    "Final Business Analysis & Executive Report",
    subtitle_style
))

story.append(Spacer(1, 15 * mm))

story.append(Paragraph(
    "<b>Business Case:</b> Evaluating the performance, "
    "customer behaviour, operational efficiency and profitability "
    "of midnight-to-4 AM grocery delivery.",
    center_style
))

story.append(Spacer(1, 12 * mm))

story.append(Paragraph(
    "Analysis Period: 3 August 2026 – 22 November 2026",
    center_style
))

story.append(Paragraph(
    "Night Service Launch: 28 September 2026",
    center_style
))

story.append(Spacer(1, 20 * mm))

story.append(Paragraph(
    "Prepared as a data analytics project",
    center_style
))

story.append(Paragraph(
    f"Report generated: {datetime.now().strftime('%d %B %Y')}",
    center_style
))

story.append(PageBreak())

# ------------------------------------------------------------
# 4. EXECUTIVE SUMMARY
# ------------------------------------------------------------

story.append(Paragraph("1. Executive Summary", heading_style))

add_paragraph(
    "ZippTo introduced midnight-to-4 AM grocery delivery across "
    "four cities on 28 September 2026. The initiative created a "
    "business question: does late-night delivery generate valuable "
    "customer activity, or does the cost of operating overnight "
    "make the service financially unattractive?"
)

add_paragraph(
    "The analysis indicates that night delivery has meaningful "
    "customer demand and repeat usage. Night orders also show "
    "better on-time delivery performance than daytime orders. "
    "However, after including rider, packaging and fixed night-store "
    "costs, the observed night contribution margin is negative."
)

add_table([
    ["Key Metric", "Result"],
    ["Total production delivered orders", "316,981"],
    ["Since-launch delivered orders", "173,726"],
    ["Since-launch night orders", "29,343"],
    ["Night share of since-launch orders", "16.89%"],
    ["Night average order value", "Rs. 475.08"],
    ["Night on-time delivery", "80.31%"],
    ["Night repeat customer rate", "85.72%"],
    ["Night contribution margin/order", "Rs. -24.36"],
    ["Day contribution margin/order", "Rs. 94.88"],
    ["Free-delivery night-order lift", "+14.85%"],
    ["Night experiment p-value", "0.0000000002"],
])

add_paragraph(
    "<b>Executive conclusion:</b> Night delivery demonstrates "
    "customer engagement potential, but the current operating model "
    "is not contribution-positive. ZippTo should improve night "
    "unit economics and continue a targeted experiment rather than "
    "roll out free delivery universally."
)

# ------------------------------------------------------------
# 5. BUSINESS QUESTIONS
# ------------------------------------------------------------

story.append(PageBreak())
story.append(Paragraph("2. Answers to the 12 Business Questions", heading_style))

business_answers = [
    [
        "Q1. How many delivered orders were generated?",
        "316,981 production delivered orders across the full analysis period."
    ],
    [
        "Q2. Which city generated the highest net GMV since launch?",
        "Bengaluru, with Rs. 32,123,771.74 in net GMV."
    ],
    [
        "Q3. What percentage of since-launch delivered orders were at night?",
        "16.89% (29,343 night orders out of 173,726 delivered orders)."
    ],
    [
        "Q4. How does night AOV compare with daytime AOV?",
        "Night: Rs. 475.08; Day: Rs. 575.30."
    ],
    [
        "Q5. How does night on-time delivery compare with daytime?",
        "Night: 80.31%; Day: 66.58%."
    ],
    [
        "Q6. What is contribution margin per order at night versus day?",
        "Night: Rs. -24.36; Day: Rs. 94.88."
    ],
    [
        "Q7. Which city has the weakest night contribution margin?",
        "Hyderabad, at Rs. -54.67 per night order."
    ],
    [
        "Q8. What is the night repeat customer rate?",
        "85.72% of customers with night orders placed at least two night orders."
    ],
    [
        "Q9. How does the refund rate compare between night and day?",
        "Night: 2.72%; Day: 1.81%."
    ],
    [
        "Q10. How many duplicate rows were removed?",
        "3,702 rows: 2,155 exact duplicates and 1,547 duplicate-ID rows."
    ],
    [
        "Q11. How many raw timestamps had explicit UTC markers?",
        "102,224 raw timestamp rows."
    ],
    [
        "Q12. What was the free-delivery experiment's night-order lift?",
        "14.85% relative lift in night orders per assigned user."
    ],
]

add_table(
    [["Business Question", "Final Answer"]] + business_answers,
    widths=[78 * mm, 95 * mm]
)

add_paragraph(
    "<b>Interpretation:</b> Bengaluru leads in net GMV, while "
    "Hyderabad requires the greatest attention on night profitability. "
    "Night delivery has lower AOV and a higher refund rate, but "
    "better on-time performance and strong repeat usage."
)

# ------------------------------------------------------------
# 6. CITY NET GMV
# ------------------------------------------------------------

story.append(PageBreak())
story.append(Paragraph("3. City-Level Net GMV", heading_style))

city_gmv = [
    ["Rank", "City", "Net GMV"],
    ["1", "Bengaluru", "Rs. 32,123,771.74"],
    ["2", "Mumbai", "Rs. 29,164,027.49"],
    ["3", "Gurugram", "Rs. 17,017,372.66"],
    ["4", "Hyderabad", "Rs. 16,815,852.52"],
]

add_table(city_gmv, widths=[25 * mm, 65 * mm, 83 * mm])

add_paragraph(
    "Net GMV includes the value of linked refunds. Refund rows "
    "were associated with their original orders by removing the "
    "'-R' suffix from refund order IDs."
)

# ------------------------------------------------------------
# 7. NIGHT VS DAY PERFORMANCE
# ------------------------------------------------------------

story.append(Paragraph("4. Night vs Day Operational Performance", heading_style))

add_table([
    ["Metric", "Night", "Day"],
    ["Delivered orders", "29,343", "144,383"],
    ["Average order value", "Rs. 475.08", "Rs. 575.30"],
    ["On-time delivery", "80.31%", "66.58%"],
    ["Refund rate", "2.72%", "1.81%"],
    ["Contribution margin/order", "Rs. -24.36", "Rs. 94.88"],
], widths=[65 * mm, 53 * mm, 55 * mm])

add_paragraph(
    "<b>Operational insight:</b> Night delivery currently performs "
    "better on on-time delivery. This suggests that overnight "
    "operations may benefit from lower operational congestion. "
    "However, the higher refund rate and lower AOV need attention."
)

add_paragraph(
    "<b>Customer insight:</b> The 85.72% night repeat rate indicates "
    "strong repeat usage among customers who have tried the service. "
    "This is an important signal of customer engagement, although "
    "it does not independently establish long-term retention."
)

# ------------------------------------------------------------
# 8. CONTRIBUTION MARGIN
# ------------------------------------------------------------

story.append(PageBreak())
story.append(Paragraph("5. Night Delivery Economics", heading_style))

add_paragraph(
    "Contribution margin was estimated using the provided cost sheet. "
    "The calculation includes gross margin on goods, delivery fees, "
    "discounts, refunds, rider costs, packaging and fixed night-store "
    "operating costs."
)

add_paragraph(
    "<b>Contribution formula:</b><br/>"
    "Net revenue = 22% × (GMV + linked refund GMV − discount) "
    "+ delivery fee<br/>"
    "Contribution = Net revenue − rider cost − packaging cost "
    "− allocated fixed night-store cost"
)

add_table([
    ["Cost Component", "Assumption"],
    ["Gross margin on goods", "22%"],
    ["Packaging cost", "Rs. 7 per order"],
    ["Night store cost", "Rs. 2,300 per enabled store per night"],
    ["Enabled night stores", "16"],
    ["Calendar nights analysed", "56"],
    ["Total enabled store-nights", "896"],
    ["Total fixed night-store cost", "Rs. 2,060,800"],
])

add_table([
    ["City", "Night Contribution Margin / Order"],
    ["Hyderabad", "Rs. -54.67"],
    ["Gurugram", "Rs. -53.49"],
    ["Mumbai", "Rs. -12.34"],
    ["Bengaluru", "Rs. -4.69"],
])

add_paragraph(
    "<b>Key finding:</b> Every city has negative night contribution "
    "margin under the current cost assumptions. Hyderabad and "
    "Gurugram are the weakest locations. Bengaluru is closest to "
    "break-even."
)

# ------------------------------------------------------------
# 9. EXPERIMENT RESULTS
# ------------------------------------------------------------

story.append(PageBreak())
story.append(Paragraph("6. Free-Delivery Experiment", heading_style))

add_paragraph(
    "The experiment compared customers assigned to a free-delivery "
    "group with customers assigned to a control group. The analysis "
    "used all assigned users as the denominator, including users "
    "who placed zero night orders."
)

add_table([
    ["Metric", "Control", "Free Delivery"],
    ["Assigned users", "20,902", "21,098"],
    ["Night orders", "13,589", "15,754"],
    ["Night orders per assigned user", "0.650129", "0.746706"],
])

add_table([
    ["Statistical Measure", "Result"],
    ["Absolute difference", "0.096577"],
    ["Relative lift", "14.85%"],
    ["Test", "Welch independent-samples t-test"],
    ["t-statistic", "6.391414"],
    ["Degrees of freedom", "41,543.08"],
    ["p-value", "0.0000000002"],
    ["95% confidence interval", "[0.066960, 0.126193]"],
    ["Significant at 5% level", "Yes"],
])

add_paragraph(
    "<b>Interpretation:</b> The free-delivery group generated "
    "approximately 14.85% more night orders per assigned user. "
    "The 95% confidence interval is entirely above zero and the "
    "p-value is below 0.05. This provides strong statistical evidence "
    "of a positive effect on night-order frequency."
)

add_paragraph(
    "<b>Important limitation:</b> Statistical significance does not "
    "mean the promotion is profitable. The experiment result measures "
    "night-order activity, not incremental profit after all operating "
    "costs, promotional costs and customer-level effects."
)

# ------------------------------------------------------------
# 10. DATA QUALITY AND METHODOLOGY
# ------------------------------------------------------------

story.append(PageBreak())
story.append(Paragraph("7. Data Quality and Methodology", heading_style))

add_table([
    ["Data Quality Check", "Result"],
    ["Original raw order rows", "340,249"],
    ["Exact duplicate rows removed", "2,155"],
    ["Duplicate order-ID rows removed", "1,547"],
    ["Total duplicate rows removed", "3,702"],
    ["Final cleaned order rows", "336,547"],
    ["Unique order IDs after cleaning", "336,547"],
    ["Unmapped cities", "0"],
    ["Missing delivery times", "18,696"],
    ["Raw timestamps with explicit UTC markers", "102,224"],
    ["Test orders excluded", "900"],
])

add_paragraph(
    "<b>Cleaning and analysis approach:</b>"
)

add_paragraph(
    "1. Removed exact duplicate records and duplicate order IDs.<br/>"
    "2. Excluded test orders from production business analysis.<br/>"
    "3. Standardized city names across source systems.<br/>"
    "4. Converted timestamps to Asia/Kolkata (IST) before "
    "classifying night and daytime orders.<br/>"
    "5. Treated night as orders placed from 00:00 through "
    "03:59 IST; 04:00 is excluded.<br/>"
    "6. Defined the post-launch period as 28 September 2026 onward.<br/>"
    "7. Linked refund rows to original orders using the refund "
    "order ID suffix.<br/>"
    "8. Used delivered production orders for the main operational "
    "and business KPI calculations."
)

add_paragraph(
    "<b>Night fixed-cost treatment:</b> The analysis included "
    "all enabled store-nights, including nights with zero orders. "
    "The period from 28 September to 22 November 2026 contains "
    "56 calendar nights."
)

# ------------------------------------------------------------
# 11. BUSINESS RECOMMENDATIONS
# ------------------------------------------------------------

story.append(PageBreak())
story.append(Paragraph("8. Business Recommendations", heading_style))

recommendations = [
    (
        "1. Avoid universal free delivery rollout",
        "The experiment shows a statistically significant increase "
        "in night-order activity, but night contribution margin "
        "remains negative."
    ),
    (
        "2. Prioritize Hyderabad and Gurugram",
        "These cities have the weakest night contribution margins. "
        "Review local demand, rider deployment, store utilization "
        "and operating costs."
    ),
    (
        "3. Improve night basket value",
        "Night AOV is lower than daytime AOV. Test bundles, minimum "
        "basket thresholds and relevant add-on recommendations."
    ),
    (
        "4. Reduce refunds",
        "Night refund rate is higher than daytime. Investigate "
        "availability, picking accuracy, substitutions and "
        "delivery-related complaints."
    ),
    (
        "5. Preserve strong delivery reliability",
        "Night on-time performance is better than daytime. Maintain "
        "the operational practices contributing to this performance."
    ),
    (
        "6. Run a targeted follow-up experiment",
        "Test free delivery only in selected cities, customer "
        "segments or basket-value bands. Measure incremental "
        "contribution profit per assigned user, not just orders."
    ),
    (
        "7. Monitor store utilization",
        "Fixed night-store costs are substantial. Review whether "
        "all enabled stores need to operate every night and assess "
        "demand-based staffing or operating schedules."
    ),
]

for heading, description in recommendations:
    story.append(KeepTogether([
        Paragraph(heading, subheading_style),
        Paragraph(description, body_style),
        Spacer(1, 5)
    ]))

# ------------------------------------------------------------
# 12. LIMITATIONS
# ------------------------------------------------------------

story.append(Paragraph("9. Limitations and Assumptions", heading_style))

add_paragraph(
    "1. Contribution margin is an estimate based on the supplied "
    "cost assumptions and recorded order data. It should not be "
    "treated as audited accounting profit."
)

add_paragraph(
    "2. The night experiment measures night orders per assigned user. "
    "A full profitability assessment must include incremental "
    "revenue, promotional expense, rider costs and fixed costs."
)

add_paragraph(
    "3. The experiment's random assignment process and implementation "
    "should be independently validated before making a permanent "
    "rollout decision."
)

add_paragraph(
    "4. The night repeat rate describes repeat ordering within the "
    "observed analysis period. It does not establish long-term "
    "customer retention."
)

add_paragraph(
    "5. Missing delivery-time values were present in the cleaned "
    "dataset. Delivery performance calculations should be interpreted "
    "in light of the records available for those metrics."
)

add_paragraph(
    "6. The analysis covers the available period through "
    "22 November 2026. Results may change with seasonality, "
    "customer mix and operating conditions."
)

# ------------------------------------------------------------
# 13. FINAL CONCLUSION
# ------------------------------------------------------------

story.append(PageBreak())
story.append(Paragraph("10. Final Conclusion", heading_style))

add_paragraph(
    "ZippTo's night-delivery service has demonstrated meaningful "
    "customer demand, strong repeat usage and better on-time "
    "performance than daytime delivery. The free-delivery experiment "
    "also produced a statistically significant 14.85% increase in "
    "night orders per assigned user."
)

add_paragraph(
    "However, current night operations generate an estimated "
    "negative contribution margin of Rs. 24.36 per order, compared "
    "with a positive daytime contribution margin of Rs. 94.88. "
    "The fixed cost of keeping night-enabled stores operational "
    "is a major factor in the economics."
)

add_paragraph(
    "<b>Final recommendation:</b> Do not discontinue night delivery "
    "solely because of current losses, and do not roll out free "
    "delivery universally. Continue the service selectively while "
    "testing improvements to basket size, store utilization, refund "
    "rates and rider economics. Make expansion decisions using "
    "incremental contribution profit as the primary success metric."
)

story.append(Spacer(1, 15))

story.append(Paragraph(
    "<b>End of Report</b>",
    center_style
))

# ------------------------------------------------------------
# 14. PDF HEADER AND FOOTER
# ------------------------------------------------------------

def add_page_number(canvas, doc):
    canvas.saveState()

    page_width, page_height = A4

    canvas.setStrokeColor(colors.HexColor("#D5DEE8"))
    canvas.line(
        18 * mm,
        15 * mm,
        page_width - 18 * mm,
        15 * mm
    )

    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#526579"))

    canvas.drawString(
        18 * mm,
        10 * mm,
        "ZippTo Night Owl Analytics | Executive Report"
    )

    canvas.drawRightString(
        page_width - 18 * mm,
        10 * mm,
        f"Page {doc.page}"
    )

    canvas.restoreState()


# ------------------------------------------------------------
# 15. GENERATE PDF
# ------------------------------------------------------------

print("\n2. GENERATING EXECUTIVE REPORT PDF")

document = SimpleDocTemplate(
    str(PDF_PATH),
    pagesize=A4,
    rightMargin=18 * mm,
    leftMargin=18 * mm,
    topMargin=18 * mm,
    bottomMargin=22 * mm,
    title="ZippTo Night Owl Analytics - Final Executive Report",
    author="ZippTo Night Owl Analytics"
)

document.build(
    story,
    onFirstPage=add_page_number,
    onLaterPages=add_page_number
)

print("\n3. REPORT GENERATED SUCCESSFULLY")
print(f"PDF: {PDF_PATH}")
print(f"File size: {PDF_PATH.stat().st_size / 1024:.2f} KB")

print("\n" + "=" * 75)
print("SCRIPT 34 COMPLETED")
print("=" * 75)
