
from pathlib import Path

import pandas as pd
import streamlit as st
import plotly.express as px

# ============================================================
# ZIPPTO NIGHT OWL ANALYTICS
# SCRIPT 35 - INTERACTIVE BUSINESS DASHBOARD
# ============================================================

ROOT = Path(__file__).resolve().parent.parent
ANALYSIS_DIR = ROOT / "outputs" / "final_business_analysis"

st.set_page_config(
    page_title="ZippTo Night Owl Analytics",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ------------------------------------------------------------
# DESIGN
# ------------------------------------------------------------

st.markdown("""
<style>
    .main {
        background-color: #F7F9FC;
    }

    .block-container {
        padding-top: 2rem;
    }

    .metric-card {
        background-color: white;
        padding: 18px;
        border-radius: 12px;
        border: 1px solid #E2E8F0;
    }

    h1, h2, h3 {
        color: #17365D;
    }

    .small-note {
        color: #64748B;
        font-size: 13px;
    }
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------
# LOAD DATA
# ------------------------------------------------------------

@st.cache_data
def load_csv(filename):
    path = ANALYSIS_DIR / filename

    if path.exists():
        return pd.read_csv(path)

    return pd.DataFrame()


answers = load_csv("business_answers.csv")
city_gmv = load_csv("city_net_gmv.csv")
city_margin = load_csv("city_night_contribution_margin.csv")
performance = load_csv("night_day_performance.csv")
contribution = load_csv("night_day_contribution_margin.csv")
refunds = load_csv("night_day_refund_rate.csv")
experiment = load_csv("experiment_night_orders.csv")


# ------------------------------------------------------------
# HELPER FUNCTIONS
# ------------------------------------------------------------

def find_column(df, keywords):
    """Find a column by matching likely words."""
    for col in df.columns:
        name = str(col).lower().replace("_", " ")

        if all(word.lower() in name for word in keywords):
            return col

    return None


def show_dataframe(df):
    if df.empty:
        st.info("No data available for this section.")
    else:
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )


def metric_card(label, value, help_text=None):
    st.metric(
        label=label,
        value=value,
        help=help_text
    )


# ------------------------------------------------------------
# SIDEBAR
# ------------------------------------------------------------

st.sidebar.title("🌙 ZippTo Analytics")

st.sidebar.markdown(
    "### Night Owl Business Analysis"
)

page = st.sidebar.radio(
    "Navigate Dashboard",
    [
        "Executive Overview",
        "12 Business Questions",
        "City Performance",
        "Experiment Analysis",
        "Data Quality & Methodology"
    ]
)

st.sidebar.divider()

st.sidebar.markdown("**Analysis Period**")
st.sidebar.write("3 August – 22 November 2026")

st.sidebar.markdown("**Night Service Launch**")
st.sidebar.write("28 September 2026")

st.sidebar.divider()

st.sidebar.caption(
    "ZippTo Night Owl Analytics | Portfolio Project"
)


# ============================================================
# PAGE 1 - EXECUTIVE OVERVIEW
# ============================================================

if page == "Executive Overview":

    st.title("🌙 ZippTo Night Owl Analytics")
    st.subheader("Executive Business Dashboard")

    st.markdown(
        "Evaluating the demand, customer behaviour, operational "
        "performance and profitability of midnight-to-4 AM delivery."
    )

    st.divider()

    st.markdown("### Business Performance at a Glance")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        metric_card("Total Delivered Orders", "316,981")

    with col2:
        metric_card("Since-Launch Orders", "173,726")

    with col3:
        metric_card("Night Orders", "29,343")

    with col4:
        metric_card("Night Order Share", "16.89%")

    col5, col6, col7, col8 = st.columns(4)

    with col5:
        metric_card("Night AOV", "₹475.08")

    with col6:
        metric_card("Night On-Time Rate", "80.31%")

    with col7:
        metric_card("Night Repeat Rate", "85.72%")

    with col8:
        metric_card("Night Refund Rate", "2.72%")

    st.divider()

    st.markdown("### Night vs Day Economics")

    economics = pd.DataFrame({
        "Period": ["Night", "Day"],
        "Contribution Margin": [-24.36, 94.88]
    })

    fig = px.bar(
        economics,
        x="Period",
        y="Contribution Margin",
        color="Period",
        title="Contribution Margin per Delivered Order",
        text="Contribution Margin",
        color_discrete_map={
            "Night": "#E76F51",
            "Day": "#2A9D8F"
        }
    )

    fig.add_hline(
        y=0,
        line_dash="dash",
        line_color="gray"
    )

    fig.update_layout(
        showlegend=False,
        yaxis_title="Contribution Margin (₹)",
        xaxis_title=""
    )

    st.plotly_chart(fig, use_container_width=True)

    st.warning(
        "Night delivery currently has negative estimated contribution "
        "margin despite strong repeat usage and improved on-time delivery."
    )

    st.markdown("### Executive Recommendation")

    st.markdown("""
    - Continue night delivery selectively.
    - Do not roll out free delivery universally yet.
    - Prioritize Hyderabad and Gurugram for cost improvement.
    - Improve basket value and reduce refunds.
    - Evaluate future experiments using incremental contribution profit.
    """)


# ============================================================
# PAGE 2 - 12 BUSINESS QUESTIONS
# ============================================================

elif page == "12 Business Questions":

    st.title("📊 Answers to 12 Business Questions")

    st.markdown(
        "Final business answers generated from the cleaned datasets."
    )

    if answers.empty:
        st.error("business_answers.csv could not be loaded.")
    else:
        st.success(
            f"{len(answers)} business question records loaded."
        )

        show_dataframe(answers)

        st.download_button(
            "Download Business Answers CSV",
            data=answers.to_csv(index=False).encode("utf-8"),
            file_name="ZippTo_Business_Answers.csv",
            mime="text/csv"
        )


# ============================================================
# PAGE 3 - CITY PERFORMANCE
# ============================================================

elif page == "City Performance":

    st.title("🏙️ City Performance Analysis")

    st.markdown("### Net GMV Since Night-Service Launch")

    if not city_gmv.empty:
        show_dataframe(city_gmv)

        city_name_col = find_column(city_gmv, ["city"])
        gmv_col = (
            find_column(city_gmv, ["net", "gmv"])
            or find_column(city_gmv, ["gmv"])
        )

        if city_name_col and gmv_col:
            chart_df = city_gmv.copy()
            chart_df[gmv_col] = pd.to_numeric(
                chart_df[gmv_col],
                errors="coerce"
            )

            fig = px.bar(
                chart_df,
                x=city_name_col,
                y=gmv_col,
                title="Net GMV by City",
                text_auto=".2s",
                color=city_name_col
            )

            fig.update_layout(
                showlegend=False,
                xaxis_title="City",
                yaxis_title="Net GMV (₹)"
            )

            st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("City GMV file is not available.")

    st.divider()

    st.markdown("### Night Contribution Margin by City")

    if not city_margin.empty:
        show_dataframe(city_margin)

        city_col = find_column(city_margin, ["city"])
        margin_col = (
            find_column(city_margin, ["contribution", "margin"])
            or find_column(city_margin, ["margin"])
        )

        if city_col and margin_col:
            chart_df = city_margin.copy()
            chart_df[margin_col] = pd.to_numeric(
                chart_df[margin_col],
                errors="coerce"
            )

            fig = px.bar(
                chart_df,
                x=city_col,
                y=margin_col,
                title="Night Contribution Margin per Order by City",
                text_auto=".2f",
                color=margin_col,
                color_continuous_scale="RdYlGn"
            )

            fig.add_hline(
                y=0,
                line_dash="dash",
                line_color="gray"
            )

            st.plotly_chart(fig, use_container_width=True)

    else:
        st.info("City contribution margin file is not available.")

    st.error(
        "Hyderabad has the weakest night contribution margin: "
        "₹-54.67 per order."
    )


# ============================================================
# PAGE 4 - EXPERIMENT ANALYSIS
# ============================================================

elif page == "Experiment Analysis":

    st.title("🧪 Free-Delivery Experiment")

    st.markdown(
        "Comparing night-order activity between control and free-delivery groups."
    )

    col1, col2 = st.columns(2)

    with col1:
        metric_card(
            "Control Orders per Assigned User",
            "0.650129"
        )

    with col2:
        metric_card(
            "Free-Delivery Orders per Assigned User",
            "0.746706"
        )

    col3, col4 = st.columns(2)

    with col3:
        metric_card("Relative Night-Order Lift", "+14.85%")

    with col4:
        metric_card("Statistical p-value", "0.0000000002")

    experiment_chart = pd.DataFrame({
        "Experiment Group": ["Control", "Free Delivery"],
        "Night Orders per Assigned User": [
            0.650129,
            0.746706
        ]
    })

    fig = px.bar(
        experiment_chart,
        x="Experiment Group",
        y="Night Orders per Assigned User",
        text="Night Orders per Assigned User",
        color="Experiment Group",
        title="Night Orders per Assigned User"
    )

    fig.update_traces(
        texttemplate="%{text:.4f}",
        textposition="outside"
    )

    fig.update_layout(showlegend=False)

    st.plotly_chart(fig, use_container_width=True)

    st.divider()

    st.markdown("### Statistical Test Results")

    statistical_results = pd.DataFrame({
        "Measure": [
            "Test",
            "Absolute Difference",
            "Relative Lift",
            "t-statistic",
            "Degrees of Freedom",
            "p-value",
            "95% Confidence Interval",
            "Significant at 5%"
        ],
        "Result": [
            "Welch independent-samples t-test",
            "0.096577",
            "14.85%",
            "6.391414",
            "41,543.08",
            "0.0000000002",
            "[0.066960, 0.126193]",
            "Yes"
        ]
    })

    show_dataframe(statistical_results)

    st.success(
        "The night-order increase is statistically significant "
        "at the 5% significance level."
    )

    st.warning(
        "Statistical significance does not establish profitability. "
        "The current estimated night contribution margin remains negative."
    )

    if not experiment.empty:
        st.markdown("### Experiment Source Data")
        show_dataframe(experiment)


# ============================================================
# PAGE 5 - DATA QUALITY
# ============================================================

elif page == "Data Quality & Methodology":

    st.title("🧹 Data Quality & Methodology")

    st.markdown("### Data Cleaning Summary")

    quality = pd.DataFrame({
        "Data Quality Metric": [
            "Original raw order rows",
            "Exact duplicate rows removed",
            "Duplicate order-ID rows removed",
            "Total duplicate rows removed",
            "Final cleaned order rows",
            "Unique order IDs",
            "Unmapped cities",
            "Missing delivery times",
            "UTC-marked raw timestamps",
            "Test orders excluded"
        ],
        "Result": [
            "340,249",
            "2,155",
            "1,547",
            "3,702",
            "336,547",
            "336,547",
            "0",
            "18,696",
            "102,224",
            "900"
        ]
    })

    show_dataframe(quality)

    st.divider()

    st.markdown("### Business Definitions")

    definitions = {
        "Night Orders": "Orders placed from 00:00 to 03:59 IST.",
        "Day Orders": "Orders placed outside the night window.",
        "Launch Date": "28 September 2026.",
        "Analysis Period": "Orders on or after the launch date for launch-related KPIs.",
        "Night Repeat Rate": "Customers with at least two night orders divided by customers with at least one night order.",
        "Refund Rate": "Absolute linked refund GMV divided by delivered GMV.",
        "Night Contribution Margin": "Estimated net revenue less rider, packaging and allocated fixed night-store costs."
    }

    for name, description in definitions.items():
        with st.expander(name):
            st.write(description)

    st.markdown("### Cost Assumptions")

    costs = pd.DataFrame({
        "Cost Component": [
            "Gross margin on goods",
            "Packaging per order",
            "Night store cost per enabled store per night",
            "Enabled stores",
            "Calendar nights",
            "Total fixed night-store cost"
        ],
        "Value": [
            "22%",
            "₹7",
            "₹2,300",
            "16",
            "56",
            "₹2,060,800"
        ]
    })

    show_dataframe(costs)

    st.caption(
        "All monetary and contribution-margin results are estimates "
        "based on the provided project data and cost assumptions."
    )


# ------------------------------------------------------------
# FOOTER
# ------------------------------------------------------------

st.divider()

st.markdown(
    "<div style='text-align:center;color:#64748B;'>"
    "ZippTo Night Owl Analytics | Final Business Analysis | 2026"
    "</div>",
    unsafe_allow_html=True
)
