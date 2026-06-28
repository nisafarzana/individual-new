import io

import pandas as pd
import streamlit as st

from pavement_analysis import analyze_pavement_data

st.set_page_config(page_title="Pavement Decision Tool", page_icon="🛣️", layout="wide")

st.title("Digital Pavement Condition Evaluation and Maintenance Decision Tool")
st.markdown(
    "A simple, professional web app for analysing pavement condition, rating PCI and IRI, and recommending maintenance action for each road section."
)

with st.expander("How to use"):
    st.markdown(
        """
        1. Upload an Excel or CSV file containing pavement inspection data.
        2. Make sure the file includes the required columns: cracking_pct, rutting_mm, potholes_count, age_years and traffic_level.
        3. Click **Analyse pavement data**.
        4. Review the KPI cards, charts, tables and maintenance recommendations.
        5. Download the analysed results as CSV or Excel.
        """
    )

with st.expander("Methodology and assumptions"):
    st.markdown(
        """
        - The app uses a transparent proxy model because the exact Excel formula was not available in the workspace.
        - PCI is estimated from cracking, rutting, potholes, age and traffic using a simple weighted formula.
        - IRI is estimated from the same indicators using a simplified linear proxy.
        - PCI rating, IRI rating and combined condition rating are based on simple engineering-style thresholds for academic use.
        - Maintenance recommendations are simplified decision rules and should be reviewed by a qualified engineer for real-world design work.
        """
    )

uploaded_file = st.file_uploader("Upload pavement dataset", type=["csv", "xlsx", "xls"])

if uploaded_file is not None:
    try:
        if uploaded_file.name.endswith(".csv"):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)

        st.success(f"Loaded {len(df)} rows from {uploaded_file.name}")
        st.subheader("Input data preview")
        st.dataframe(df.head(), use_container_width=True)

        st.caption("Required columns: cracking_pct, rutting_mm, potholes_count, age_years, traffic_level, and optional segment_id")
        with st.expander("Detected columns"):
            st.write(sorted(df.columns.tolist()))

        if st.button("Analyse pavement data", type="primary"):
            with st.spinner("Analysing pavement condition..."):
                result = analyze_pavement_data(df)

            if result.empty:
                st.warning("No valid rows remained after cleaning the uploaded data.")
                st.stop()

            st.subheader("Summary dashboard")
            col1, col2, col3, col4, col5 = st.columns(5)
            col1.metric("Total sections", len(result))
            col2.metric("Average PCI", round(float(result["pci_score"].mean()), 2))
            col3.metric("Average IRI", round(float(result["iri_estimate"].mean()), 2))
            col4.metric("Poor sections", int((result["combined_condition_rating"].isin(["Poor", "Very Poor"])).sum()))
            col5.metric("Overall condition", result["combined_condition_rating"].mode().iloc[0])

            st.subheader("Charts")
            chart_col1, chart_col2 = st.columns(2)
            with chart_col1:
                st.markdown("**PCI by section**")
                pci_chart = result[["segment_id", "pci_score"]].rename(columns={"segment_id": "Section", "pci_score": "PCI"})
                st.bar_chart(pci_chart.set_index("Section"))
            with chart_col2:
                st.markdown("**IRI by section**")
                iri_chart = result[["segment_id", "iri_estimate"]].rename(columns={"segment_id": "Section", "iri_estimate": "IRI"})
                st.bar_chart(iri_chart.set_index("Section"))

            st.markdown("**Defect distribution by section**")
            defect_chart = result[["segment_id", "cracking_pct", "rutting_mm", "potholes_count"]].rename(
                columns={
                    "segment_id": "Section",
                    "cracking_pct": "Cracking (%)",
                    "rutting_mm": "Rutting (mm)",
                    "potholes_count": "Potholes",
                }
            )
            st.bar_chart(defect_chart.set_index("Section"))

            rating_counts = result["combined_condition_rating"].value_counts().reset_index()
            rating_counts.columns = ["Condition", "Sections"]
            st.markdown("**Condition rating distribution**")
            st.bar_chart(rating_counts.set_index("Condition"))

            st.subheader("Analysis results")
            display_columns = [
                "segment_id",
                "cracking_pct",
                "rutting_mm",
                "potholes_count",
                "pci_score",
                "pci_rating",
                "iri_estimate",
                "iri_rating",
                "combined_condition_rating",
                "section_recommendation",
            ]
            st.dataframe(result[display_columns], use_container_width=True)

            st.subheader("Defect analysis by section")
            defect_table = result[
                [
                    "segment_id",
                    "cracking_pct",
                    "rutting_mm",
                    "potholes_count",
                    "cracking_recommendation",
                    "rutting_recommendation",
                    "pothole_recommendation",
                ]
            ]
            st.dataframe(defect_table, use_container_width=True)

            st.subheader("Recommended maintenance actions")
            st.dataframe(
                result[["segment_id", "section_recommendation", "cracking_recommendation", "rutting_recommendation", "pothole_recommendation"]],
                use_container_width=True,
            )

            st.subheader("Download results")
            csv_bytes = result.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="Download as CSV",
                data=csv_bytes,
                file_name="pavement_analysis_results.csv",
                mime="text/csv",
            )

            excel_buffer = io.BytesIO()
            with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
                result.to_excel(writer, sheet_name="Analysis Results", index=False)
            excel_buffer.seek(0)
            st.download_button(
                label="Download as Excel",
                data=excel_buffer,
                file_name="pavement_analysis_results.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

    except Exception as exc:
        st.error(f"Unable to analyse the uploaded file: {exc}")
else:
    st.info("Please upload an Excel or CSV file to begin.")
    st.caption("Expected columns: cracking_pct, rutting_mm, potholes_count, age_years, traffic_level, and optional segment_id")
