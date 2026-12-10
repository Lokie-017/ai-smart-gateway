
import os
import sqlite3
import json
import urllib.request
import urllib.error
from pathlib import Path
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from app.cache import ResponseCache


# ==========================================
# 1. CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "gateway.db"

HEALTH_URL = os.getenv(
    "GATEWAY_HEALTH_URL",
    "http://127.0.0.1:8000/v1/health/providers"
)   

st.set_page_config(
    page_title="AI Smart Gateway",
    page_icon="🤖",
    layout="wide"
)


# ==========================================
# 2. HEADER
# ==========================================

st.title("🤖 AI Smart Gateway")
st.subheader("LLMOps Monitoring Dashboard")

st.caption(
    "Monitor API requests, cost, models, "
    "cache performance and provider health."
)

if st.button("🔄 Refresh Dashboard"):
    st.rerun()


# ==========================================
# 3. DATABASE CONNECTION
# ==========================================

if not DB_PATH.exists():
    st.error("gateway.db not found.")
    st.stop()

try:
    connection = sqlite3.connect(DB_PATH)

    df = pd.read_sql_query(
        """
        SELECT
            id,
            prompt,
            model,
            provider,
            input_tokens,
            output_tokens,
            latency,
            cost,
            success,
            complexity,
            route_reason,
            error,
            created_at
        FROM request_logs
        ORDER BY id DESC
        """,
        connection
    )

    connection.close()

except Exception as error:
    st.error(f"Database error: {error}")
    st.stop()


# ==========================================
# 4. DATA CLEANING
# ==========================================

if df.empty:
    st.info("No API requests found. Send requests to your gateway first.")
    st.stop()

numeric_columns = [
    "input_tokens",
    "output_tokens",
    "latency",
    "cost"
]

for column in numeric_columns:
    df[column] = pd.to_numeric(
        df[column],
        errors="coerce"
    ).fillna(0)

df["success"] = (
    df["success"]
    .astype(str)
    .str.lower()
    .isin(["1", "true", "yes"])
)

df["model"] = df["model"].fillna("Unknown")
df["provider"] = df["provider"].fillna("Unknown")

df["created_at"] = pd.to_datetime(
    df["created_at"],
    errors="coerce"
)

df["date"] = df["created_at"].dt.date


# ==========================================
# 5. OVERVIEW
# ==========================================

st.divider()
st.header("📊 Dashboard Overview")

total_requests = len(df)
successful = int(df["success"].sum())
failed = total_requests - successful

success_rate = (
    successful / total_requests * 100
)

total_cost = df["cost"].sum()
average_latency = df["latency"].mean()

total_tokens = (
    df["input_tokens"].sum()
    + df["output_tokens"].sum()
)

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Requests", total_requests)
col2.metric("Successful", successful)
col3.metric("Failed", failed)
col4.metric("Success Rate", f"{success_rate:.2f}%")

col1, col2, col3 = st.columns(3)

col1.metric("Total API Cost", f"${total_cost:.6f}")
col2.metric("Average Latency", f"{average_latency:.2f} sec")
col3.metric("Total Tokens", f"{int(total_tokens):,}")


# ==========================================
# 6. COST ALERTS
# ==========================================

st.divider()
st.header("💰 API Cost Alerts")

daily_budget = st.number_input(
    "Set your daily API budget ($)",
    min_value=0.01,
    value=1.00,
    step=0.50
)

today = date.today()

today_cost = df.loc[
    df["date"] == today,
    "cost"
].sum()

st.metric(
    "Today's API Spending",
    f"${today_cost:.6f}"
)

budget_percentage = (
    today_cost / daily_budget * 100
)

st.progress(
    min(budget_percentage / 100, 1.0)
)

st.write(f"Budget used: {budget_percentage:.2f}%")

if today_cost >= daily_budget:
    st.error("Daily API budget exceeded!")

elif today_cost >= daily_budget * 0.8:
    st.warning("Warning: You have used 80% of your budget.")

else:
    st.success("Your API spending is within budget.")


# ==========================================
# 7. REQUEST FILTERS
# ==========================================

st.divider()
st.header("🔎 Request Search and Filters")

filtered_df = df.copy()

col1, col2 = st.columns(2)

with col1:
    models = sorted(df["model"].unique().tolist())

    selected_model = st.selectbox(
        "Select Model",
        ["All"] + models
    )

with col2:
    providers = sorted(df["provider"].unique().tolist())

    selected_provider = st.selectbox(
        "Select Provider",
        ["All"] + providers
    )

col1, col2 = st.columns(2)

with col1:
    status = st.selectbox(
        "Request Status",
        ["All", "Success", "Failed"]
    )

with col2:
    search_text = st.text_input(
        "Search prompt or error"
    )

valid_dates = df["date"].dropna()

if not valid_dates.empty:

    col1, col2 = st.columns(2)

    with col1:
        start_date = st.date_input(
            "Start Date",
            value=min(valid_dates)
        )

    with col2:
        end_date = st.date_input(
            "End Date",
            value=max(valid_dates)
        )

    if start_date > end_date:
        st.warning("Start date cannot be after end date.")
    else:
        filtered_df = filtered_df[
            filtered_df["date"].between(start_date, end_date)
        ]

if selected_model != "All":
    filtered_df = filtered_df[
        filtered_df["model"] == selected_model
    ]

if selected_provider != "All":
    filtered_df = filtered_df[
        filtered_df["provider"] == selected_provider
    ]

if status == "Success":
    filtered_df = filtered_df[filtered_df["success"]]

elif status == "Failed":
    filtered_df = filtered_df[~filtered_df["success"]]

if search_text:
    matches = (
        filtered_df["prompt"].fillna("").str.contains(
            search_text, case=False, regex=False
        )
        |
        filtered_df["error"].fillna("").str.contains(
            search_text, case=False, regex=False
        )
    )

    filtered_df = filtered_df[matches]

st.write(f"Matching requests: {len(filtered_df)}")

st.dataframe(
    filtered_df[
        [
            "id",
            "model",
            "provider",
            "input_tokens",
            "output_tokens",
            "latency",
            "cost",
            "success",
            "created_at"
        ]
    ],
    use_container_width=True,
    hide_index=True
)


# ==========================================
# 8. MODEL ANALYTICS
# ==========================================

st.divider()
st.header("🤖 Model Analytics")

col1, col2 = st.columns(2)

with col1:
    st.subheader("Model Usage")

    st.bar_chart(
        df["model"].value_counts()
    )

with col2:
    st.subheader("Provider Usage")

    st.bar_chart(
        df["provider"].value_counts()
    )

model_summary = df.groupby("model").agg(
    total_requests=("id", "count"),
    average_latency=("latency", "mean"),
    total_cost=("cost", "sum"),
    total_tokens=("input_tokens", "sum")
)

st.subheader("Model Performance Comparison")

st.dataframe(
    model_summary.round(5),
    use_container_width=True
)


# ==========================================
# 9. DAILY ANALYTICS
# ==========================================

st.divider()
st.header("📅 Daily API Analytics")

daily_df = df.dropna(subset=["date"]).copy()

if not daily_df.empty:

    daily_summary = daily_df.groupby("date").agg(
        requests=("id", "count"),
        cost=("cost", "sum")
    )

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Daily Requests")
        st.bar_chart(daily_summary["requests"])

    with col2:
        st.subheader("Daily Cost")
        st.bar_chart(daily_summary["cost"])


# ==========================================
# 10. CACHE ANALYTICS
# ==========================================

st.divider()
st.header("⚡ Cache Analytics")

try:
    cache = ResponseCache(db_path=DB_PATH)
    cache_stats = cache.get_stats()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Cache Hits",
        cache_stats["cache_hits"]
    )

    col2.metric(
        "Cache Misses",
        cache_stats["cache_misses"]
    )

    col3.metric(
        "Cache Hit Rate",
        f"{cache_stats['hit_rate']}%"
    )

    col4.metric(
        "Active Cache Entries",
        cache_stats["active_entries"]
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Cache Requests",
        cache_stats["total_requests"]
    )

    col2.metric(
        "Cache Writes",
        cache_stats["total_writes"]
    )

    col3.metric(
        "Expired Entries",
        cache_stats["expired_entries"]
    )

    st.caption(
        "Cache hits mean the gateway reused a stored response "
        "instead of making a new provider request."
    )

except Exception as error:
    st.warning(f"Cache analytics unavailable: {error}")


# ==========================================
# 11. PROVIDER HEALTH MONITORING
# ==========================================

st.divider()
st.header("❤️ Provider Health Monitoring")

st.caption(
    "Reads the health endpoint exposed by your FastAPI gateway."
)

try:
    request = urllib.request.Request(
        HEALTH_URL,
        headers={"Accept": "application/json"}
    )

    with urllib.request.urlopen(request, timeout=3) as response:
        health_data = json.loads(response.read().decode("utf-8"))

    st.success("Gateway health endpoint is reachable.")

    if isinstance(health_data, dict):
        st.json(health_data)
    else:
        st.write(health_data)

except urllib.error.HTTPError as error:
    st.error(f"Health endpoint returned HTTP {error.code}.")

except Exception as error:
    st.warning(
        "Cannot reach provider health endpoint. "
        "Make sure FastAPI is running."
    )
    st.caption(str(error))


# ==========================================
# 12. FOOTER
# ==========================================

st.divider()

st.caption(
    "AI Smart Gateway | LLMOps Monitoring Platform"
)
