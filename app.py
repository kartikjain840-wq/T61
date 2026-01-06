import streamlit as st
import pandas as pd
from pathlib import Path

st.set_page_config(page_title="Timetable Dashboard", layout="wide")
st.title("Timetable Dashboard")

FILE_PATH = Path(__file__).parent / "timetable.csv"

if not FILE_PATH.exists():
    st.error("timetable.csv not found.")
    st.stop()

df = pd.read_csv(FILE_PATH)

# normalize headers
df.columns = [c.strip().lower().replace("_", " ") for c in df.columns]

required = ["date", "day", "subject", "start time", "end time", "location"]
missing = [c for c in required if c not in df.columns]
if missing:
    st.error(f"Missing columns: {', '.join(missing)}")
    st.stop()

# ------- CLEAN + SORT -------
df["date_parsed"] = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")
df["start_parsed"] = pd.to_datetime(df["start time"], format="%I.%M%p", errors="coerce")

subjects = sorted(df["subject"].dropna().unique())
selected = st.multiselect("Select subjects", subjects)

filtered = df[df["subject"].isin(selected)] if selected else df.copy()

filtered = filtered.sort_values(["date_parsed", "start_parsed"])
filtered = filtered.reset_index(drop=True)

# --------- VIEW SELECTOR ---------
view = st.radio(
    "View mode",
    ["Table", "Calendar"],
    horizontal=True
)

# --------- NEW COLOR PALETTE (soft pastel) ---------
PALETTE = [
    "#E3F2FD",  # blue
    "#FCE4EC",  # pink
    "#E8F5E9",  # green
    "#FFF3E0",  # orange
    "#EDE7F6",  # purple
    "#FFFDE7",  # yellow
]

# --------- TABLE VIEW ---------
if view == "Table":

    unique_dates = filtered["date"].unique()
    date_color_map = {d: PALETTE[i % len(PALETTE)] for i, d in enumerate(unique_dates)}

    def color_by_date(row):
        return [f"background-color: {date_color_map[row['date']]}"] * len(row)

    table = (
        filtered[["date", "day", "subject", "start time", "end time", "location"]]
        .style
        .apply(color_by_date, axis=1)
        .hide_index()
    )

    st.subheader("Schedule — Table View")
    st.write(table, unsafe_allow_html=True)

# --------- CALENDAR VIEW ---------
else:
    st.subheader("Schedule — Calendar View")

    # group by date
    for date, group in filtered.groupby("date"):
        st.markdown(
            f"<div style='padding:10px 0;font-weight:700;font-size:18px;'>{date}</div>",
            unsafe_allow_html=True,
        )

        # cards layout
        cols = st.columns(2)
        i = 0

        for _, row in group.iterrows():
            with cols[i % 2]:
                st.markdown(
                    f"""
                    <div style="
                        background:{PALETTE[i % len(PALETTE)]};
                        padding:14px;
                        border-radius:14px;
                        margin-bottom:10px;
                        border:1px solid #e5e7eb;
                    ">
                        <div><b>{row['subject']}</b></div>
                        <div>{row['day']}</div>
                        <div>{row['start time']} – {row['end time']}</div>
                        <div>{row['location']}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            i += 1

# --------- DOWNLOAD ---------
csv_bytes = (
    filtered[["date", "day", "subject", "start time", "end time", "location"]]
    .to_csv(index=False)
    .encode("utf-8")
)

st.download_button(
    "Download timetable (CSV)",
    csv_bytes,
    "timetable.csv",
    "text/csv",
)
