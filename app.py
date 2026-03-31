import streamlit as st
import requests
import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import plotly.express as px
from streamlit_autorefresh import st_autorefresh

# -----------------------------
# CONFIG
# -----------------------------
API_KEY = "pub_d173cb160d284f6bb5f58d6ab5d95901"
DEFAULT_TOPIC = "war"

st.set_page_config(page_title="Breaking News Panic Index", layout="wide")

st.title("🚨 Breaking News Panic Index")

# -----------------------------
# AUTO REFRESH (every 2 mins)
# -----------------------------
st_autorefresh(interval=120 * 1000, key="refresh")

# -----------------------------
# FUNCTIONS
# -----------------------------

@st.cache_data(ttl=300)  # cache for 5 minutes
def fetch_news(api_key, query):
    url = f"https://newsdata.io/api/1/news?apikey={api_key}&q={query}&language=en"

    try:
        response = requests.get(url, timeout=10)
        data = response.json()

        # # Debug (optional)
        # st.write("Raw API response:", data)

        # Case 1: API error
        if data.get("status") == "error":
            st.error(f"API Error: {data.get('message', 'Unknown error')}")
            return None

        # Case 2: Success but no results
        articles = data.get("results")

        if not articles:
            st.warning("⚠️ API returned no articles for this topic.")
            return []

        return articles

    except Exception as e:
        st.error(f"Exception occurred: {e}")
        return None


def get_sentiment_df(articles):
    """Analyze sentiment of articles and return a DataFrame"""
    analyzer = SentimentIntensityAnalyzer()
    data = []

    for article in articles:
        title = article.get("title", "")
        if title and len(title) > 20:  # filter junk
            sentiment = analyzer.polarity_scores(title)["compound"]
            data.append({"Title": title, "Sentiment": sentiment})

    df = pd.DataFrame(data)

    # Remove duplicates
    df = df.drop_duplicates(subset="Title")

    return df


def calculate_panic_index(df):
    """Weighted Panic Index"""
    negative_scores = df["Sentiment"].apply(lambda x: abs(x) if x < 0 else 0)
    panic_index = (negative_scores.sum() / len(df)) * 100
    return panic_index


# -----------------------------
# USER INPUT
# -----------------------------
keyword = st.sidebar.text_input("Enter topic", DEFAULT_TOPIC)

# -----------------------------
# MAIN LOGIC
# -----------------------------
articles = fetch_news(API_KEY, keyword)

if not articles:
    st.error("❌ Failed to fetch real data. Check API key or rate limits.")
    st.stop()

df = get_sentiment_df(articles)

if df.empty:
    st.warning("⚠️ No valid articles found.")
    st.stop()

# Sort by most negative (impact first)
df = df.sort_values(by="Sentiment")

# -----------------------------
# PANIC INDEX
# -----------------------------
panic_index = calculate_panic_index(df)

col1, col2 = st.columns(2)

with col1:
    st.metric("🔥 Panic Index (%)", round(panic_index, 2))

with col2:
    if panic_index > 70:
        st.error("🚨 HIGH PANIC")
    elif panic_index > 40:
        st.warning("⚠️ MODERATE PANIC")
    else:
        st.success("✅ LOW PANIC")

# -----------------------------
# VISUALIZATION
# -----------------------------
fig = px.histogram(df, x="Sentiment", nbins=20,
                   title=f"Sentiment Distribution for '{keyword}'")
st.plotly_chart(fig, use_container_width=True)

# -----------------------------
# EXTRA ANALYTICS
# -----------------------------
st.subheader("📊 Sentiment Summary")
st.write(df["Sentiment"].describe())

# -----------------------------
# NEWS DISPLAY
# -----------------------------
st.subheader("📰 Latest News (Most Impactful First)")

for i, row in df.iterrows():
    sentiment = row["Sentiment"]

    if sentiment < -0.3:
        emoji = "🔴"
    elif sentiment < 0:
        emoji = "🟠"
    else:
        emoji = "🟢"

    st.write(f"{emoji} {row['Title']} (Sentiment: {sentiment:.2f})")