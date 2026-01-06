import streamlit as st
import pandas as pd
from pathlib import Path
from datetime import datetime, date, timedelta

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

# -------- PARSE + CLEAN --------
df["date_parsed"] = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")
df["start_parsed"] = pd.to_datetime(df["start time"], format="%I.%M%p", errors="coerce")

# ONLY CLASSES FROM TODAY ONWARD
today = pd.to_datetime(date.today())
df = df[df["date_parsed"] >= today]

# sort
df = df.sort_values(["date_parsed", "start_parsed"]).reset_index(drop=True)

# subject filter
subjects = sorted(df["subject"].dropna().unique())
selected = st.multiselect("Select subjects", subjects)

filtered = df[df["subject"].isin(selected)] if selected else df.copy()

# ------- VIEW SELECTOR -------
view = st.radio(
    "View mode",
    ["Table", "Calendar (Cards)", "Week Grid"],
    horizontal=True
)

# ------- COLORS -------
PALETTE = [
    "#E3F2FD",
    "#FCE4EC",
    "#E8F5E9",
    "#FFF3E0",
    "#EDE7F6",
    "#FFFDE7",
]


# ===== TABLE VIEW =====
if view == "Table":
    unique_dates = filtered["date"].unique()
    date_color_map = {d: PALETTE[i % len(PALETTE)] for i, d in enumerate(unique_dates)}

    def color_by_date(row):
        return [f"background-color: {date_color_map[row['date']]}"] * len(row)

    styled = (
        filtered[["date", "day", "subject", "start time", "end time", "location"]]
        .style.apply(color_by_date, axis=1)
        .hide_index()
    )

    st.subheader("Schedule — Table View")
    st.write(styled, unsafe_allow_html=True)


# ===== CALENDAR (CARDS) =====
elif view == "Calendar (Cards)":
    st.subheader("Schedule — Calendar View")

    for date_value, group in filtered.groupby("date"):
        st.markdown(
            f"<h4 style='margin-top:14px'>{date_value}</h4>",
            unsafe_allow_html=True
        )

        cols = st.columns(2)
        i = 0

        for _, row in group.iterrows():
            with cols[i % 2]:
                st.markdown(
                    f"""
                    <div style="
                        background:{PALETTE[i % len(PALETTE)]};
                        padding:12px;
                        margin-bottom:10px;
                        border-radius:14px;
                        border:1px solid #e5e7eb;
                    ">
                        <b>{row['subject']}</b><br>
                        {row['day']}<br>
                        {row['start time']} – {row['end time']}<br>
                        {row['location']}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            i += 1


# ===== WEEK GRID (Mon–Sun) =====
else:
    st.subheader("Schedule — Week Grid")

    # find start of the week (Monday)
    def week_start(d):
        return d - timedelta(days=d.weekday())

    filtered["week_start"] = filtered["date_parsed"].apply(week_start)

    for week, group in filtered.groupby("week_start"):
        st.markdown(
            f"<h4>Week starting {week.date()}</h4>",
            unsafe_allow_html=True
        )

        # grid columns Mon–Sun
        days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        cols = st.columns(7)

        for i, day in enumerate(days):
            with cols[i]:
                st.markdown(f"<b>{day}</b>", unsafe_allow_html=True)

                day_rows = group[group["day"].str.startswith(day[:3], na=False)]

                if day_rows.empty:
                    st.caption("—")
                    continue

                j = 0
                for _, row in day_rows.iterrows():
                    st.markdown(
                        f"""
                        <div style="
                            background:{PALETTE[j % len(PALETTE)]};
                            padding:10px;
                            border-radius:10px;
                            margin-bottom:8px;
                            border:1px solid #e5e7eb;
                        ">
                            <b>{row['subject']}</b><br>
                            {row['start time']} – {row['end time']}<br>
                            {row['location']}
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    j += 1


# -------- DOWNLOAD --------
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
