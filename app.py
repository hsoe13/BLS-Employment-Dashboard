#Development Resources:

#YouTube tutorials: Used as learning references for Python, Streamlit, data visualization, and dashboard development.
    #link to YouTube: https://www.youtube.com/watch?v=asFqpMDSPdM
    #link to YouTube:https://www.youtube.com/watch?v=p2pXpcXPoGk&t=233s
#ChatGPT: Used for code explanations, and improving dashboard functionality.
    #Use ChatGPT on to improve Section 2, 3, 4, 6. 
#The rest are my Original Code


import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(page_title="U.S. Employment Dashboard", page_icon="📊", layout="wide")

# ==================================================
# 2. DASHBOARD DESIGN
# ==================================================

st.markdown("""
<style>
.main {background-color: #FFFFFF;}
h1, h2, h3, p, label, span {color: #000000;}
[data-testid="stAppViewContainer"], [data-testid="stHeader"], [data-testid="stSidebar"] {background-color: #FFFFFF;}
[data-testid="stMetric"] {background-color: white; border: 1px solid #E2E8F0; padding: 18px; border-radius: 10px;}
</style>
""", unsafe_allow_html=True)

# ==================================================
# 3. LOAD DATA
# ==================================================

DATA_FILE = Path(__file__).resolve().parent / "data" / "BLS_Employment_Data.csv"

@st.cache_data
def load_data():
    df = pd.read_csv(DATA_FILE)

    month_order = {"January": 1, "February": 2, "March": 3, "April": 4, "May": 5, "June": 6, "July": 7, "August": 8, "September": 9, "October": 10, "November": 11, "December": 12}

    df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
    df["Month_Number"] = df["Month"].map(month_order)

    df["Date"] = pd.to_datetime(dict(year=df["Year"], month=df["Month_Number"], day=1), errors="coerce")
    df = df.dropna(subset=["Date"]).copy()

    for column in df.columns:
        if column not in ["Year", "Month", "Date", "Month_Number"]:
            df[column] = pd.to_numeric(df[column], errors="coerce")

    return df.sort_values("Date").reset_index(drop=True)


try:
    df = load_data()

except FileNotFoundError:
    st.error("Dataset not found. Please check that data/BLS_Employment_Data.csv exists in your repository.")
    st.stop()

except Exception as error:
    st.error(f"Unable to load dataset: {error}")
    st.stop()

if df.empty:
    st.error("The dataset contains no usable monthly records.")
    st.stop()

# ==================================================
# 4. LABOR FORCE INDICATORS
# ==================================================

labor_indicators = [
    "Unemployment Rate",
    "Labor Force Participation Rate",
    "Employment Population Ratio"
]

available_labor = [x for x in labor_indicators if x in df.columns]

if not available_labor:
    st.error("No labor force indicators were found in the dataset.")
    st.stop()

# ==================================================
# 5. HEADER
# ==================================================

st.title("U.S. Employment Statistics Dashboard")

st.markdown("Explore the U.S. labor force trends, employment levels, unemployment rates, and labor force participation using monthly data from the U.S. Bureau of Labor Statistics.")

latest_date = df["Date"].max()

st.caption(f"Data period: {df['Date'].min():%B %Y} – {latest_date:%B %Y} | Source: U.S. Bureau of Labor Statistics")

# ==================================================
# 6. SIDEBAR FILTERS
# ==================================================

st.sidebar.title("Dashboard Filters")
st.sidebar.markdown("### Date Range")

dashboard_start = pd.Timestamp("2026-01-01").date()

min_date = max(df["Date"].min().date(), dashboard_start)
max_date = df["Date"].max().date()

if min_date > max_date:
    st.error("No data is available from January 2026 onward.")
    st.stop()

start_date = st.sidebar.date_input("Start date", value=min_date, min_value=min_date, max_value=max_date)

end_date = st.sidebar.date_input("End date", value=max_date, min_value=min_date, max_value=max_date)

if start_date > end_date:
    st.error("Start date cannot be after end date.")
    st.stop()

filtered_df = df[(df["Date"] >= pd.Timestamp(start_date)) & (df["Date"] <= pd.Timestamp(end_date))].copy()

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
    ("Civilian Labor Force", "Civilian Labor Force", "number"),
    ("Unemployment Rate", "Unemployment Rate", "percent"),
    ("Employed Persons", "Employed Persons", "number"),
    ("Labor Force Participation", "Labor Force Participation Rate", "percent")
]

for container, (label, column, metric_type) in zip(metric_columns, key_metrics):
    if column in filtered_df.columns:
        value = latest[column]

        if pd.notna(value):
            display_value = f"{value:.1f}%" if metric_type == "percent" else f"{value:,.0f}"
            container.metric(label=label, value=display_value)
        else:
            container.metric(label, "N/A")

st.caption(f"Latest available observation in selected period: {latest['Date']:%B %Y}")

# ==================================================
# 8. LABOR FORCE TRENDS
# ==================================================

st.header("Labor Force Statistics")

selected_labor = st.selectbox("Select a labor force indicator", available_labor, key="labor_select")

fig = px.line(filtered_df, x="Date", y=selected_labor, markers=True, title=f"{selected_labor} Over Time")

fig.update_layout(
    plot_bgcolor="white",
    paper_bgcolor="white",
    font=dict(color="black", size=13),
    xaxis=dict(
        color="black",
        title=dict(text="Month", font=dict(color="black")),
        tickfont=dict(color="black")
    ),
    yaxis=dict(
        color="black",
        title=dict(text=selected_labor, font=dict(color="black")),
        tickfont=dict(color="black")
    ),
    title_font=dict(color="black"),
    hovermode="x unified"
)

st.plotly_chart(fig, use_container_width=True)

# ==================================================
# 9. Bar Charts
# ==================================================
# $$$$$$$$$$$$$$$$$ EMPLOYED PERSONS BAR CHART
st.subheader("Monthly Overview")

bar_df = filtered_df.dropna(subset=["Employed Persons"]).copy()
bar_df = bar_df.sort_values("Date")
bar_df["All"] = bar_df["Date"].dt.strftime("%b %Y")

soe = px.bar(
    bar_df,
    x="All",
    y="Employed Persons",
    text_auto=".1f",
    title="Employed Persons per Selected Month/Year"
)

soe.update_traces(
    marker_color="#142D4E",
    textposition="outside",
    textfont=dict(color="black", size=12)
)

min_value = bar_df["Employed Persons"].min()
max_value = bar_df["Employed Persons"].max()

soe.update_layout(
    plot_bgcolor="white",
    paper_bgcolor="white",
    font=dict(color="black", size=13),
    xaxis=dict(
        title=dict(text="Month/Year", font=dict(color="black")),
        color="black",
        showgrid=False,
        tickfont=dict(color="black")
    ),
    yaxis=dict(
        title=dict(text="Employed Persons (Thousands)", font=dict(color="black")),
        color="black",
        showgrid=False,
        tickfont=dict(color="black"),
        range=[min_value * 0.995, max_value * 1.005]
    ),
    title_font=dict(color="black"),
    hovermode="x unified"
)

st.plotly_chart(soe, use_container_width=True)

# $$$$$$$$$$$$$$$$$ Unemployed Persons BAR CHART

soe = px.bar(
    bar_df,
    x="All",
    y="Unemployed Persons",
    text_auto=".1f",
    title="Employed Persons per Selected Month/Year"
)

soe.update_traces(
    marker_color="#142D4E",
    textposition="outside",
    textfont=dict(color="black", size=12)
)

min_value = bar_df["Unemployed Persons"].min()
max_value = bar_df["Unemployed Persons"].max()

soe.update_layout(
    plot_bgcolor="white",
    paper_bgcolor="white",
    font=dict(color="black", size=13),
    xaxis=dict(
        title=dict(text="Month/Year", font=dict(color="black")),
        color="black",
        showgrid=False,
        tickfont=dict(color="black")
    ),
    yaxis=dict(
        title=dict(text="Unemployed Persons (Thousands)", font=dict(color="black")),
        color="black",
        showgrid=False,
        tickfont=dict(color="black"),
        range=[min_value * 0.995, max_value * 1.005]
    ),
    title_font=dict(color="black"),
    hovermode="x unified"
)

st.plotly_chart(soe, use_container_width=True)

# $$$$$$$$$$$$$$$$$ Civilian Labor Force BAR CHART

soe = px.bar(
    bar_df,
    x="All",
    y="Civilian Labor Force",
    text_auto=".1f",
    title="Civilian Labor Force per Selected Month/Year"
)

soe.update_traces(
    marker_color="#142D4E",
    textposition="outside",
    textfont=dict(color="black", size=12)
)

min_value = bar_df["Civilian Labor Force"].min()
max_value = bar_df["Civilian Labor Force"].max()

soe.update_layout(
    plot_bgcolor="white",
    paper_bgcolor="white",
    font=dict(color="black", size=13),
    xaxis=dict(
        title=dict(text="Month/Year", font=dict(color="black")),
        color="black",
        showgrid=False,
        tickfont=dict(color="black")
    ),
    yaxis=dict(
        title=dict(text="Civilian Labor Force (Thousands)", font=dict(color="black")),
        color="black",
        showgrid=False,
        tickfont=dict(color="black"),
        range=[min_value * 0.995, max_value * 1.005]
    ),
    title_font=dict(color="black"),
    hovermode="x unified"
)

st.plotly_chart(soe, use_container_width=True)
# ==================================================
# 10. DATA TABLE
# ==================================================

st.header("Monthly Employment Data")

display_df = filtered_df.drop(columns=["Date", "Month_Number"], errors="ignore")
st.dataframe(display_df, use_container_width=True, hide_index=True)

# ==================================================
# 11. DOWNLOAD DATA
# ==================================================

st.header("Download Data")

download_df = filtered_df.drop(columns=["Date", "Month_Number"], errors="ignore")
csv = download_df.to_csv(index=False).encode("utf-8")

st.download_button(
    label="Download Filtered Employment Data",
    data=csv,
    file_name="BLS_Employment_Data.csv",
    mime="text/csv"
)

# ==================================================
# 12. FOOTER
# ==================================================

st.divider()

st.markdown("""
**Data Source:** U.S. Bureau of Labor Statistics (BLS)

**Update Process:** Monthly data is retrieved through the BLS Public API using GitHub Actions.

**Development Resources:

**YouTube tutorials: Used as learning references for Python, Streamlit, data visualization, and dashboard development.

**link to YouTube: https://www.youtube.com/watch?v=asFqpMDSPdM

**link to YouTube: https://www.youtube.com/watch?v=p2pXpcXPoGk&t=233s
""")

#Development Resources:

#YouTube tutorials: Used as learning references for Python, Streamlit, data visualization, and dashboard development.
    #link to YouTube: https://www.youtube.com/watch?v=asFqpMDSPdM
    #link to YouTube:https://www.youtube.com/watch?v=p2pXpcXPoGk&t=233s
#ChatGPT: Used for code explanations, and improving dashboard functionality.
    #Use ChatGPT on to improve Section 2, 3, 4, 6. 
#The rest are my Original Code

