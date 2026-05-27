import streamlit as st
import pandas as pd
import plotly.express as px
from logic import assign_electives


# =========================================================
# App Initialization & Page Settings
# =========================================================
st.set_page_config(
    page_title="Dual Electives Allocation Simulator", layout="wide")

st.title("🎓 Dual Electives Allocation Simulator")
st.caption("Developed by BA Tech Team")

# Initialize Session States
if "allocated_df" not in st.session_state:
    st.session_state.allocated_df = None
if "initial_capacity" not in st.session_state:
    st.session_state.initial_capacity = None

# =========================================================
# Tabs Layout
# =========================================================
tab1, tab2 = st.tabs(["📂 Upload Configuration Files", "📊 Assignment Results"])

# =========================================================
# TAB 1: Upload & Process Engine
# =========================================================
with tab1:
    st.header("Upload Configuration Files")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("1. Capacity File")
        capacity_file = st.file_uploader(
            "Upload Electives Capacity (XLSX)", type=["xlsx"], key="cap"
        )

        with st.expander("View Expected Template Structure"):
            st.dataframe(
                pd.DataFrame(
                    {
                        "Elective": [
                            "Data Analytics",
                            "Digital Marketing",
                            "Strategic Management",
                        ],
                        "Capacity": [21, 34, 29],
                    }
                ),
                use_container_width=True,
            )

    with col2:
        st.subheader("2. Electives Choices File")
        choices_file = st.file_uploader(
            "Upload Student Choices & GPA (XLSX)", type=["xlsx"], key="choices"
        )

        with st.expander("View Expected Template Structure"):
            st.dataframe(
                pd.DataFrame(
                    {
                        "Student_ID": ["STU00000001", "STU00000002"],
                        "Name": ["Student 1", "Student 2"],
                        "GPA": [3.20, 2.94],
                        "Elective_Choice_1": [
                            "Innovation Lab",
                            "Financial Planning",
                        ],
                        "Elective_Choice_2": [
                            "Digital Marketing",
                            "Leadership Development",
                        ],
                    }
                ),
                use_container_width=True,
            )

    st.markdown("---")

    if capacity_file and choices_file:
        try:
            # 1. Base read from raw buffers
            df_cap = pd.read_excel(capacity_file)
            df_students = pd.read_excel(choices_file)

            # 2. Automated Deep Data Cleaning Phase (Removes hidden whitespaces)
            # Cleans strings, handles Excel's common non-breaking spaces (\xa0)
            for col in df_cap.columns:
                if df_cap[col].dtype == "object":
                    df_cap[col] = (
                        df_cap[col]
                        .astype(str)
                        .str.replace(r"[\xa0\s]+", " ", regex=True)
                        .str.strip()
                    )

            for col in df_students.columns:
                if df_students[col].dtype == "object":
                    df_students[col] = (
                        df_students[col]
                        .astype(str)
                        .str.replace(r"[\xa0\s]+", " ", regex=True)
                        .str.strip()
                    )

            choice_cols = [f"Elective_Choice_{i}" for i in range(1, 7)]

            # --- Pre-Allocation Interactive Summaries & Capacity Visualizations ---
            st.subheader(
                "📊 Cleaned Pre-Allocation Metrics & Live Warning Trackers")

            # Calculate metrics
            total_seats_available = df_cap["Capacity"].sum()
            required_seats = len(df_students) * 2

            v_col1, v_col2 = st.columns(2)
            v_col1.metric("Total System Seat Capacity", total_seats_available)
            v_col2.metric("Total Seats Requested (Students × 2)",
                          required_seats)

            # Validation Warnings Check
            if required_seats > total_seats_available:
                st.warning(
                    f"⚠️ **Validation Warning:** System capacity is insufficient! "
                    f"You have {required_seats} slots requested but only {total_seats_available} total spaces available. "
                    f"Some students will miss their second allocation elective entirely!"
                )

            # Build a standalone, non-melted exact demand chart
            demand_records = []
            for col in choice_cols:
                if col in df_students.columns:
                    temp = df_students[["Student_ID", col]].dropna()
                    temp.columns = ["Student_ID", "Elective"]
                    demand_records.append(temp)

            if demand_records:
                df_demand_pool = pd.concat(demand_records)
                # Deduplicate to find how many unique human beings want each course
                df_demand_unique = df_demand_pool.drop_duplicates(
                    subset=["Student_ID", "Elective"]
                )
                df_demand_counts = (
                    df_demand_unique.groupby("Elective")
                    .size()
                    .reset_index(name="Elective Total")
                )

                # Merge capacity data side-by-side with unique demand counts
                df_chart_compare = pd.merge(
                    df_cap, df_demand_counts, on="Elective", how="outer"
                ).fillna(0)

                df_melted_compare = df_chart_compare.melt(
                    id_vars=["Elective"],
                    value_vars=["Capacity", "Elective Total"],
                    var_name="Metric Type",
                    value_name="Count",
                )

                fig_preview = px.bar(
                    df_melted_compare,
                    x="Elective",
                    y="Count",
                    color="Metric Type",
                    barmode="group",
                    title="Class Capacity vs. Elective Total (regardless of choices)",
                    text_auto=True,
                )
                st.plotly_chart(fig_preview, use_container_width=True)

            # --- Allocation Button Engine ---
            if st.button(
                "🚀 Run Allocation Engine", type="primary", use_container_width=True
            ):
                capacity_series = df_cap.set_index("Elective")["Capacity"]

                # Cache initial capacity dictionary to session state
                st.session_state.initial_capacity = capacity_series.to_dict()

                # Sort by GPA Descending safely per rules specification
                df_students_sorted = df_students.sort_values(
                    by="GPA", ascending=False
                ).reset_index(drop=True)

                # Process using our core mathematical routing rule algorithm
                res_df = assign_electives(
                    df_students_sorted, capacity_series, choice_cols
                )

                # Save execution details safely inside state memory maps
                st.session_state.allocated_df = res_df
                st.success(
                    "🎉 Allocation engine finished processing records completely! Navigate to the 'Assignment Results' tab to view."
                )

        except Exception as e:
            st.error(f"❌ Structural Processing Error: {str(e)}")
    else:
        st.info(
            "💡 Please upload both required Excel spreadsheets above to activate the simulation engine."
        )


# =========================================================
# TAB 2: Results Analysis Dashboard
# =========================================================
with tab2:
    st.header("Allocation Results Dashboard")

    if st.session_state.allocated_df is None:
        st.info("Run the allocation process on Tab 1 first.")
    else:
        results_df = st.session_state.allocated_df

        # --- High-Level Allocation Metrics ---
        total_students = len(results_df)
        fully_allocated = results_df[
            results_df["Allocated_Elective_2"].notna()
        ].shape[0]
        partially_allocated = total_students - fully_allocated

        m_col1, m_col2, m_col3 = st.columns(3)
        m_col1.metric("Total Students Processed", total_students)
        m_col2.metric("Fully Allocated (2 Electives)", fully_allocated)
        m_col3.metric("Partially/Unallocated Students", partially_allocated)

        st.divider()

        # --- Visualizations ---
        c1, c2 = st.columns(2)

        with c1:
            st.subheader("🎯 Satisfaction Analysis")
            ranks = pd.concat(
                [
                    results_df["Allocation_Rank_1"],
                    results_df["Allocation_Rank_2"],
                ]
            )
            rank_counts = (
                ranks.astype(str).value_counts().reset_index(name="Count")
            )
            rank_counts.columns = ["Choice Rank", "Count"]

            fig_pie = px.pie(
                rank_counts,
                names="Choice Rank",
                values="Count",
                title="Allocation Priority Distribution",
                hole=0.4,
            )
            st.plotly_chart(fig_pie, use_container_width=True)

        with c2:
            st.subheader("📈 Choice Popularity Stack")
            choice_cols = [f"Elective_Choice_{i}" for i in range(1, 7)]
            preference_data = []

            for i, col in enumerate(choice_cols, start=1):
                if col in results_df.columns:
                    temp = results_df[[col]].copy()
                    temp.columns = ["Elective"]
                    temp["Choice_Rank"] = f"Choice {i}"
                    preference_data.append(temp)

            preference_df = pd.concat(preference_data)
            preference_summary = (
                preference_df.groupby(["Elective", "Choice_Rank"])
                .size()
                .reset_index(name="Count")
            )

            fig_stack = px.bar(
                preference_summary,
                x="Elective",
                y="Count",
                color="Choice_Rank",
                title="Elective Popularity by Choice Preference Rank",
                barmode="stack",
                text_auto=True,
            )
            st.plotly_chart(fig_stack, use_container_width=True)

        # --- Results Table ---
        st.subheader("📋 Assignment Breakdown Table")
        st.dataframe(results_df, use_container_width=True)

        st.divider()

        # --- Download Options ---
        st.subheader("📥 Export Final Data Sheets")
        csv_data = results_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download Completed Allocations (CSV)",
            data=csv_data,
            file_name="final_elective_allocations.csv",
            mime="text/csv",
            use_container_width=False,
        )
