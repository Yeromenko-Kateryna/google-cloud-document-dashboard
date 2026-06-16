import json
import os
import pandas as pd
import streamlit as st

try:
    from google.cloud import bigquery
    HAS_BQ_CLIENT = True
except ImportError:
    HAS_BQ_CLIENT = False


st.set_page_config(
    page_title="DocuStream - Serverless Document Processing Dashboard",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)


def local_css():
    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap');

        html, body, [class*="css"], .stMarkdown, p, div, span, label, select, input {
            font-family: 'Outfit', sans-serif !important;
        }

        .main {
            background-color: #0E1117;
            color: #E0E6ED;
        }

        .header-container {
            background: linear-gradient(135deg, #7F00FF 0%, #FF007F 100%);
            padding: 2.5rem;
            border-radius: 16px;
            margin-bottom: 2rem;
            box-shadow: 0 8px 32px 0 rgba(127, 0, 255, 0.2);
            text-align: center;
            border: 1px solid rgba(255, 255, 255, 0.1);
        }

        .header-title {
            color: #FFFFFF !important;
            font-size: 2.8rem !important;
            font-weight: 800 !important;
            letter-spacing: -1px;
            margin-bottom: 0.2rem;
            text-shadow: 0px 4px 10px rgba(0, 0, 0, 0.3);
        }

        .header-subtitle {
            color: rgba(255, 255, 255, 0.85) !important;
            font-size: 1.15rem !important;
            font-weight: 400 !important;
        }

        .metric-card {
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid rgba(255, 255, 255, 0.05);
            border-radius: 12px;
            padding: 1.5rem;
            box-shadow: 0 4px 20px 0 rgba(0, 0, 0, 0.2);
            text-align: center;
            height: 100%;
        }

        .metric-label {
            font-size: 0.95rem;
            font-weight: 600;
            color: #8C9BAB;
            text-transform: uppercase;
            letter-spacing: 1.2px;
            margin-bottom: 0.5rem;
        }

        .metric-value {
            font-size: 2.2rem;
            font-weight: 800;
            color: #FFFFFF;
            background: linear-gradient(135deg, #00C6FF 0%, #0072FF 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .metric-value-accent {
            background: linear-gradient(135deg, #f953c6 0%, #b91d73 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        div[data-testid="stDataFrame"] {
            border: 1px solid rgba(255, 255, 255, 0.05) !important;
            border-radius: 12px;
            padding: 0.5rem;
            background: rgba(255, 255, 255, 0.01);
        }

        .footer {
            text-align: center;
            padding: 2rem 0;
            font-size: 0.85rem;
            color: #57606A;
            border-top: 1px solid rgba(255, 255, 255, 0.05);
            margin-top: 3rem;
        }
        </style>
    """, unsafe_allow_html=True)


def normalize_tags(value):
    if value is None:
        return []

    if isinstance(value, list):
        return [str(tag).strip() for tag in value if str(tag).strip()]

    if isinstance(value, str):
        return [tag.strip() for tag in value.split(",") if tag.strip()]

    return [str(value).strip()] if str(value).strip() else []


def tags_to_display(value):
    return ", ".join(normalize_tags(value))


def format_datetime_value(value):
    if value is None or value == "":
        return ""

    try:
        if hasattr(value, "strftime"):
            return value.strftime("%Y-%m-%d %H:%M")
    except Exception:
        pass

    try:
        numeric_value = float(value)

        if numeric_value > 10**12:
            return pd.to_datetime(numeric_value, unit="ms", errors="coerce").strftime("%Y-%m-%d %H:%M")

        if numeric_value > 10**9:
            return pd.to_datetime(numeric_value, unit="s", errors="coerce").strftime("%Y-%m-%d %H:%M")
    except Exception:
        pass

    try:
        parsed = pd.to_datetime(value, errors="coerce")

        if pd.isna(parsed):
            return str(value)

        return parsed.strftime("%Y-%m-%d %H:%M")
    except Exception:
        return str(value)


def format_datetime_column(series):
    return series.apply(format_datetime_value)


def prepare_dataframe(df):
    expected_columns = ["filename", "upload_date", "tags", "word_count", "processed_at"]

    if df is None or df.empty:
        return pd.DataFrame(columns=expected_columns)

    if "date" in df.columns and "upload_date" not in df.columns:
        df = df.rename(columns={"date": "upload_date"})

    for column in expected_columns:
        if column not in df.columns:
            df[column] = "" if column != "word_count" else 0

    df["tags"] = df["tags"].apply(normalize_tags)
    df["word_count"] = pd.to_numeric(df["word_count"], errors="coerce").fillna(0).astype(int)

    df["upload_date"] = format_datetime_column(df["upload_date"])
    df["processed_at"] = format_datetime_column(df["processed_at"])

    return df[expected_columns]


def load_mock_data():
    mock_file = os.path.join(os.path.dirname(__file__), "..", "mock_metadata.json")

    if not os.path.exists(mock_file):
        return pd.DataFrame(columns=["filename", "upload_date", "tags", "word_count", "processed_at"])

    with open(mock_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    df = pd.DataFrame(data)

    return prepare_dataframe(df)


def load_data():
    project_id = os.environ.get("PROJECT_ID")
    dataset_name = os.environ.get("BQ_DATASET", "document_pipeline")
    table_name = os.environ.get("BQ_TABLE", "metadata")
    mock_dashboard = os.environ.get("MOCK_DASHBOARD", "false").lower() == "true"

    if mock_dashboard:
        return load_mock_data(), "Mock JSON (Forced)", None

    if not HAS_BQ_CLIENT:
        return load_mock_data(), "Mock JSON (Missing SDK)", "google-cloud-bigquery library is not installed."

    try:
        client = bigquery.Client(project=project_id)
        active_project = project_id or client.project

        if not active_project:
            raise ValueError("Project ID was not passed and could not be determined from the environment.")

        query = f"""
            SELECT
                filename,
                date,
                tags,
                word_count,
                processed_at
            FROM `{active_project}.{dataset_name}.{table_name}`
            ORDER BY processed_at DESC
        """

        query_job = client.query(query)

        try:
            df = query_job.to_dataframe()
        except Exception:
            rows = []
            for row in query_job.result():
                rows.append({
                    "filename": row.filename,
                    "date": row.date,
                    "tags": row.tags,
                    "word_count": row.word_count,
                    "processed_at": row.processed_at,
                })
            df = pd.DataFrame(rows)

        return prepare_dataframe(df), f"BigQuery ({active_project})", None

    except Exception as e:
        return load_mock_data(), "Mock JSON (Fallback)", str(e)


local_css()

df, data_source, error_message = load_data()

st.markdown("""
    <div class="header-container">
        <h1 class="header-title">⚡ DocuStream</h1>
        <p class="header-subtitle">Serverless Event-Driven Document Processing Pipeline Dashboard</p>
    </div>
""", unsafe_allow_html=True)

st.sidebar.markdown("### 📊 Data Connection")

if "BigQuery" in data_source:
    st.sidebar.success(f"🟢 Connected: {data_source}")
    st.sidebar.caption("Pipeline telemetry is actively streaming live from BigQuery.")
else:
    st.sidebar.warning(f"⚠️ Mode: {data_source}")
    if error_message:
        st.sidebar.error(f"Details:\n{error_message}")
    st.sidebar.caption("Loading simulated metrics from local json file.")

st.sidebar.markdown("---")
st.sidebar.markdown("### 🔍 Filter Documents")

search_query = st.sidebar.text_input("Search Filename", placeholder="e.g. annual_report")

all_tags = set()
for tag_list in df["tags"].dropna():
    all_tags.update(normalize_tags(tag_list))

sorted_tags = sorted(all_tags)

selected_tags = st.sidebar.multiselect(
    "Filter by Tags",
    options=sorted_tags,
    default=[]
)

max_wc = int(df["word_count"].max()) if len(df) > 0 else 1000

min_wc_filter = st.sidebar.slider(
    "Minimum Word Count",
    min_value=0,
    max_value=max_wc,
    value=0
)

filtered_df = df.copy()

if search_query:
    filtered_df = filtered_df[
        filtered_df["filename"].str.contains(search_query, case=False, na=False)
    ]

if selected_tags:
    filtered_df = filtered_df[
        filtered_df["tags"].apply(
            lambda doc_tags: any(tag in normalize_tags(doc_tags) for tag in selected_tags)
        )
    ]

filtered_df = filtered_df[filtered_df["word_count"] >= min_wc_filter]

total_docs = len(filtered_df)
total_words = int(filtered_df["word_count"].sum()) if total_docs > 0 else 0
avg_words = round(filtered_df["word_count"].mean()) if total_docs > 0 else 0

filtered_tags = []
for tags in filtered_df["tags"].dropna():
    filtered_tags.extend(normalize_tags(tags))

most_active_tag = max(set(filtered_tags), key=filtered_tags.count) if filtered_tags else "N/A"

m_col1, m_col2, m_col3, m_col4 = st.columns(4)

with m_col1:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Processed Files</div>
            <div class="metric-value">{total_docs}</div>
        </div>
    """, unsafe_allow_html=True)

with m_col2:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Total Word Count</div>
            <div class="metric-value">{total_words:,}</div>
        </div>
    """, unsafe_allow_html=True)

with m_col3:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Average Length</div>
            <div class="metric-value">{avg_words} words</div>
        </div>
    """, unsafe_allow_html=True)

with m_col4:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Top Category Tag</div>
            <div class="metric-value metric-value-accent">{most_active_tag}</div>
        </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)
st.markdown("### 📁 Processed Files Registry")

if len(filtered_df) > 0:
    display_df = filtered_df.copy()
    display_df["tags"] = display_df["tags"].apply(tags_to_display)

    display_df = display_df[["filename", "upload_date", "tags", "word_count", "processed_at"]]

    st.dataframe(
        display_df,
        use_container_width=True,
        column_config={
            "filename": st.column_config.TextColumn("Filename"),
            "upload_date": st.column_config.TextColumn("Uploaded At"),
            "tags": st.column_config.TextColumn("Extracted Tags"),
            "word_count": st.column_config.NumberColumn("Word Count", format="%d"),
            "processed_at": st.column_config.TextColumn("Processed At"),
        },
    )
else:
    st.warning("No documents matching the active filter criteria were found.")

st.markdown("""
    <div class="footer">
        DocuStream Serverless Document Pipeline &copy; 2026. Built with Streamlit, Flask, and Google Cloud Platform.
    </div>
""", unsafe_allow_html=True)