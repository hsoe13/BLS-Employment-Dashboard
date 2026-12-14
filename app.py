
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="U.S. Employment Dashboard",
    page_icon="📊",
    layout="wide"
)

# ==================================================
# 2. DASHBOARD DESIGN
# ==================================================

st.markdown("""
<style>
    .main {
        background-color: #F8FAFC;
    }

    h1 {
        color: #17365D;
    }

    h2, h3 {
        color: #24476B;
    }

    [data-testid="stMetric"] {
        background-color: white;
        border: 1px solid #E2E8F0;
        padding: 18px;
        border-radius: 10px;
    }
</style>
""", unsafe_allow_html=True)

# ==================================================
# 3. LOAD DATA
# ==================================================

DATA_FILE = (
    Path(__file__).resolve().parent
    / "data"
    / "BLS_Employment_Data.csv"
)

@st.cache_data
def load_data():

    df = pd.read_csv(DATA_FILE)

    month_order = {
        "January": 1,
        "February": 2,
        "March": 3,
        "April": 4,
        "May": 5,
        "June": 6,
        "July": 7,
        "August": 8,
        "September": 9,
        "October": 10,
        "November": 11,
        "December": 12
    }

    df["Year"] = pd.to_numeric(
        df["Year"], errors="coerce"
    )

    df["Month_Number"] = df["Month"].map(month_order)

    df["Date"] = pd.to_datetime(
        dict(
            year=df["Year"],
            month=df["Month_Number"],
            day=1
        ),
        errors="coerce"
    )

    df = df.dropna(subset=["Date"]).copy()

    for column in df.columns:
        if column not in [
            "Year", "Month", "Date", "Month_Number"
        ]:
            df[column] = pd.to_numeric(
                df[column], errors="coerce"
            )

    df = df.sort_values("Date").reset_index(drop=True)

    return df


try:
    df = load_data()

except FileNotFoundError:
    st.error(
        "Dataset not found. Please check that "
        "data/BLS_Employment_Data.csv exists in your repository."
    )
    st.stop()

except Exception as error:
    st.error(f"Unable to load dataset: {error}")
    st.stop()


if df.empty:
    st.error("The dataset contains no usable monthly records.")
    st.stop()

# ==================================================
# 4. INDICATOR GROUPS
# ==================================================

labor_indicators = [
    "Civilian Labor Force",
    "Employed Persons",
    "Unemployed Persons",
    "Unemployment Rate",
    "Labor Force Participation Rate",
    "Employment Population Ratio"
]

employment_indicators = [
    "Total Nonfarm Employment",
    "Total Private Employment"
]

industry_indicators = [
    "Mining and Logging Employment",
    "Construction Employment",
    "Manufacturing Employment",
    "Trade Transportation Utilities Employment",
    "Information Employment",
    "Financial Activities Employment",
    "Professional Business Services Employment",
    "Education Health Services Employment",
    "Leisure Hospitality Employment",
    "Other Services Employment",
    "Government Employment"
]

earnings_indicators = [
    "Average Weekly Hours",
    "Average Hourly Earnings"
]

# ==================================================
# 5. HEADER
# ==================================================

st.title("U.S. Employment Statistics Dashboard")

st.markdown("""
Explore employment trends, unemployment rates, labor force
participation, industry employment, and average earnings
using monthly data from the U.S. Bureau of Labor Statistics.
""")

latest_date = df["Date"].max()

st.caption(
    f"Data period: {df['Date'].min():%B %Y} – "
    f"{latest_date:%B %Y} | "
    f"Source: U.S. Bureau of Labor Statistics"
)

# ==================================================
# 6. SIDEBAR FILTERS
# ==================================================

st.sidebar.title("Dashboard Filters")

st.sidebar.markdown("### Date Range")

min_date = df["Date"].min().date()
max_date = df["Date"].max().date()

start_date = st.sidebar.date_input(
    "Start date",
    value=min_date,
    min_value=min_date,
    max_value=max_date
)

end_date = st.sidebar.date_input(
    "End date",
    value=max_date,
    min_value=min_date,
    max_value=max_date
)

if start_date > end_date:
    st.error("Start date cannot be after end date.")
    st.stop()

filtered_df = df[
    (df["Date"] >= pd.Timestamp(start_date))
    & (df["Date"] <= pd.Timestamp(end_date))
].copy()

if filtered_df.empty:
    st.warning("No data available for this date range.")
    st.stop()

latest = filtered_df.iloc[-1]

# ==================================================
# 7. KEY EMPLOYMENT INDICATORS
# ==================================================

st.header("Key Employment Indicators")

metric_columns = st.columns(4)

key_metrics = [
    ("Total Nonfarm Employment",
     "Total Nonfarm Employment", "number"),

    ("Unemployment Rate",
     "Unemployment Rate", "percent"),

    ("Employed Persons",
     "Employed Persons", "number"),

    ("Labor Force Participation",
     "Labor Force Participation Rate", "percent")
]

for container, (label, column, metric_type) in zip(
    metric_columns, key_metrics
):

    if column in filtered_df.columns:

        value = latest[column]

        if pd.notna(value):

            if metric_type == "percent":
                display_value = f"{value:.1f}%"
            else:
                display_value = f"{value:,.0f}"

            container.metric(
                label=label,
                value=display_value
            )

        else:
            container.metric(label, "N/A")

st.caption(
    f"Latest available observation in selected period: "
    f"{latest['Date']:%B %Y}"
)

# ==================================================
# 8. EMPLOYMENT TRENDS
# ==================================================

st.header("Employment Trends")

available_labor = [
    x for x in labor_indicators
    if x in filtered_df.columns
]

available_employment = [
    x for x in employment_indicators
    if x in filtered_df.columns
]

available_industry = [
    x for x in industry_indicators
    if x in filtered_df.columns
]

available_earnings = [
    x for x in earnings_indicators
    if x in filtered_df.columns
]

tab1, tab2, tab3, tab4 = st.tabs([
    "Labor Force",
    "Employment",
    "Industry",
    "Earnings & Hours"
])

# --------------------------------------------------
# TAB 1: LABOR FORCE
# --------------------------------------------------

with tab1:

    st.subheader("Labor Force Statistics")

    selected_labor = st.selectbox(
        "Select a labor force indicator",
        available_labor,
        key="labor_select"
    )

    fig = px.line(
        filtered_df,
        x="Date",
        y=selected_labor,
        markers=True,
        title=f"{selected_labor} Over Time"
    )

    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        xaxis_title="Month",
        yaxis_title=selected_labor,
        hovermode="x unified"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# --------------------------------------------------
# TAB 2: EMPLOYMENT
# --------------------------------------------------

with tab2:

    st.subheader("Overall Employment")

    selected_employment = st.multiselect(
        "Select employment indicators",
        available_employment,
        default=available_employment
    )

    if selected_employment:

        employment_data = filtered_df[
            ["Date"] + selected_employment
        ].melt(
            id_vars="Date",
            var_name="Indicator",
            value_name="Employment"
        )

        fig = px.line(
            employment_data,
            x="Date",
            y="Employment",
            color="Indicator",
            markers=True,
            title="Employment Trends"
        )

        fig.update_layout(
            plot_bgcolor="white",
            paper_bgcolor="white",
            xaxis_title="Month",
            yaxis_title="Employment (Thousands)",
            hovermode="x unified"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

# --------------------------------------------------
# TAB 3: INDUSTRY
# --------------------------------------------------

with tab3:

    st.subheader("Employment by Industry")

    selected_industries = st.multiselect(
        "Select industries to compare",
        available_industry,
        default=available_industry
    )

    if selected_industries:

        industry_data = filtered_df[
            ["Date"] + selected_industries
        ].melt(
            id_vars="Date",
            var_name="Industry",
            value_name="Employment"
        )

        fig = px.line(
            industry_data,
            x="Date",
            y="Employment",
            color="Industry",
            markers=True,
            title="Monthly Employment by Industry"
        )

        fig.update_layout(
            plot_bgcolor="white",
            paper_bgcolor="white",
            xaxis_title="Month",
            yaxis_title="Employment (Thousands)",
            hovermode="x unified",
            legend_title="Industry"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        # Latest industry employment comparison

        st.subheader("Latest Industry Comparison")

        latest_industry = filtered_df.iloc[-1][
            selected_industries
        ].dropna().sort_values(ascending=False)

        industry_bar = px.bar(
            x=latest_industry.values,
            y=latest_industry.index,
            orientation="h",
            title="Employment by Industry - Latest Selected Month",
            labels={
                "x": "Employment (Thousands)",
                "y": "Industry"
            }
        )

        industry_bar.update_layout(
            plot_bgcolor="white",
            paper_bgcolor="white",
            yaxis={"categoryorder": "total ascending"}
        )

        st.plotly_chart(
            industry_bar,
            use_container_width=True
        )

# --------------------------------------------------
# TAB 4: EARNINGS AND HOURS
# --------------------------------------------------

with tab4:

    st.subheader("Average Earnings and Working Hours")

    selected_earnings = st.selectbox(
        "Select an indicator",
        available_earnings,
        key="earnings_select"
    )

    fig = px.line(
        filtered_df,
        x="Date",
        y=selected_earnings,
        markers=True,
        title=f"{selected_earnings} Over Time"
    )

    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        xaxis_title="Month",
        yaxis_title=selected_earnings,
        hovermode="x unified"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# ==================================================
# 9. DATA TABLE
# ==================================================

st.header("Monthly Employment Data")

with st.expander("View Complete Dataset"):

    display_df = filtered_df.drop(
        columns=["Date", "Month_Number"],
        errors="ignore"
    )

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True
    )

# ==================================================
# 10. DOWNLOAD DATA
# ==================================================

st.header("Download Data")

download_df = filtered_df.drop(
    columns=["Date", "Month_Number"],
    errors="ignore"
)

csv = download_df.to_csv(index=False).encode("utf-8")

st.download_button(
    label="Download Filtered Employment Data",
    data=csv,
    file_name="BLS_Employment_Data.csv",
    mime="text/csv"
)

# ==================================================
# 11. FOOTER
# ==================================================

st.divider()

st.markdown("""
**Data Source:** U.S. Bureau of Labor Statistics (BLS)

**Update Process:** Monthly data is retrieved through the BLS
Public API using GitHub Actions. The dashboard reads the saved
CSV dataset and does not make API requests when visitors open it.
""")
