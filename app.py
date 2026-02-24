import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(layout="wide")
st.title("Provisional Natality Data Dashboard")
st.caption("Birth Analysis by State and Gender")

REQUIRED_FIELDS = [
    "state_of_residence",
    "month",
    "month_code",
    "year_code",
    "sex_of_infant",
    "births",
]

try:
    df = pd.read_csv("Provisional_Natality_2025_CDC.csv")
    df.columns = [
        c.strip().lower().replace(" ", "_")
        for c in df.columns
    ]
    missing = [f for f in REQUIRED_FIELDS if f not in df.columns]
    if missing:
        st.error(f"Missing required logical fields: {missing}")
        st.write("Actual column names:", df.columns.tolist())
        st.stop()
    df["births"] = pd.to_numeric(df["births"], errors="coerce")
    df = df.dropna(subset=["births"])
except FileNotFoundError:
    st.error("Dataset file not found in repository.")
    st.stop()
except Exception as e:
    st.error(f"Error loading dataset: {e}")
    st.stop()

month_sel = st.sidebar.multiselect(
    "Month",
    options=["All"] + sorted(df["month"].dropna().unique().astype(str).tolist()),
    default=["All"],
)
gender_sel = st.sidebar.multiselect(
    "Gender",
    options=["All"] + sorted(df["sex_of_infant"].dropna().unique().astype(str).tolist()),
    default=["All"],
)
state_sel = st.sidebar.multiselect(
    "State",
    options=["All"] + sorted(df["state_of_residence"].dropna().unique().astype(str).tolist()),
    default=["All"],
)

filtered = df.copy()
if "All" not in month_sel and month_sel:
    filtered = filtered[filtered["month"].isin(month_sel)]
if "All" not in gender_sel and gender_sel:
    filtered = filtered[filtered["sex_of_infant"].isin(gender_sel)]
if "All" not in state_sel and state_sel:
    filtered = filtered[filtered["state_of_residence"].isin(state_sel)]

if filtered.empty:
    st.warning("No data matches the selected filters.")

agg_df = (
    filtered.groupby(["state_of_residence", "sex_of_infant"], as_index=False)["births"]
    .sum()
    .sort_values("state_of_residence")
)

fig = px.bar(
    agg_df,
    x="state_of_residence",
    y="births",
    color="sex_of_infant",
    template="plotly_white",
    title="Total Births by State and Gender",
    labels={"sex_of_infant": "Gender"},
)
fig.update_layout(legend_title="Gender")
st.plotly_chart(fig, use_container_width=True)

pop_path = "state_population.csv"
try:
    pop_df = pd.read_csv(pop_path)
    pop_df.columns = [c.strip().lower().replace(" ", "_") for c in pop_df.columns]
    if "state_of_residence" in pop_df.columns and "population" in pop_df.columns:
        pop_df["population"] = pd.to_numeric(pop_df["population"], errors="coerce")
        pop_df = pop_df.dropna(subset=["population"])
        agg_with_pop = agg_df.merge(
            pop_df[["state_of_residence", "population"]],
            on="state_of_residence",
            how="left",
        )
        agg_with_pop["births_per_1000"] = (
            agg_with_pop["births"] / agg_with_pop["population"] * 1000
        )
        agg_with_pop = agg_with_pop.dropna(subset=["births_per_1000"])
        if not agg_with_pop.empty:
            fig2 = px.bar(
                agg_with_pop,
                x="state_of_residence",
                y="births_per_1000",
                color="sex_of_infant",
                template="plotly_white",
                title="Births per 1,000 Population by State and Gender",
                labels={"sex_of_infant": "Gender", "births_per_1000": "Births per 1,000"},
            )
            fig2.update_layout(legend_title="Gender")
            st.plotly_chart(fig2, use_container_width=True)
except FileNotFoundError:
    pass
except Exception:
    pass

st.dataframe(filtered, use_container_width=True, hide_index=True)
