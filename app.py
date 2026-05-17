"""
Routefy - Route reliability and event discovery for Helsinki
Main Streamlit application entry point.
"""
import streamlit as st
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Page configuration - page_title fixes the "app" label in sidebar
st.set_page_config(
    page_title="Routefy",
    page_icon="🚍",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "About": "Routefy - Reittien luotettavuus + tapahtumahaku Helsingissä"
    }
)

# Sidebar
with st.sidebar:
    st.title("🚍 Routefy")
    st.markdown("Reittien luotettavuus + tapahtumahaku")

    # Mode indicator
    demo_mode = os.getenv("DEMO_MODE", "true").lower() == "true"
    if demo_mode:
        st.info("📦 Demotila aktiivinen")
    else:
        st.success("🟢 Reaaliaikainen tila")

    st.markdown("---")

    st.markdown("""
    ### Navigoi
    - 🏠 **Matkaopas** - Etsi luotettavin reitti
    - 🎭 **Etsi tapahtumat** - Löydä tapahtumia

    ### Tietoa
    Data lähteet:
    - Digitransit (HSL)
    - Linked Events Helsinki
    - Digitraffic
    """)

# Main page content
st.title("🚍 Routefy")
st.markdown("""
### Tervetuloa!

Routefy auttaa sinua löytämään luotettavimman reitin tällä hetkellä yhdistämällä:
- 🚇 Joukkoliikenteen reitityksen
- ⚠️ Reaaliaikaiset häiriöilmoitukset
- 🎭 Tapahtumatiedot (ruuhkaennuste)

Valitse vasemmalta:
- **Matkaopas** - Suunnittele luotettava matka
- **Etsi tapahtumat** - Löydä tapahtumia ja reitti sinne
""")

st.markdown("---")

# Live stats - fetch real data
@st.cache_data(ttl=120)  # Cache for 2 minutes
def fetch_live_stats():
    """Fetch real stats from APIs."""
    alert_count = 0
    event_count = 0

    # Fetch real alert count from Digitransit
    try:
        import httpx
        api_key = os.getenv("DIGITRANSIT_API_KEY", "")
        api_url = os.getenv(
            "DIGITRANSIT_API_URL",
            "https://api.digitransit.fi/routing/v2/hsl/gtfs/v1"
        )
        headers = {
            "Content-Type": "application/json",
            "digitransit-subscription-key": api_key
        }
        query = "{ alerts { alertHeaderText } }"
        response = httpx.post(
            api_url,
            json={"query": query},
            headers=headers,
            timeout=5.0
        )
        if response.status_code == 200:
            data = response.json()
            alerts = data.get("data", {}).get("alerts", [])
            alert_count = len(alerts)
    except Exception:
        alert_count = None  # None means we couldn't fetch

    # Fetch real event count from Linked Events
    try:
        from datetime import datetime, timedelta
        now = datetime.now()
        params = {
            "start": now.strftime("%Y-%m-%d"),
            "end": (now + timedelta(days=1)).strftime("%Y-%m-%d"),
            "page_size": 1  # We only need the count
        }
        response = httpx.get(
            "http://api.hel.fi/linkedevents/v1/event/",
            params=params,
            timeout=5.0
        )
        if response.status_code == 200:
            data = response.json()
            event_count = data.get("meta", {}).get("count", 0)
    except Exception:
        event_count = None

    return alert_count, event_count


# Show stats
col1, col2, col3 = st.columns(3)

demo_mode = os.getenv("DEMO_MODE", "true").lower() == "true"

if demo_mode:
    # Demo mode - show static stats
    with col1:
        st.metric("Aktiiviset häiriöt", "2", help="Tämänhetkiset häiriöilmoitukset (demo)")
    with col2:
        st.metric("Tapahtumat tänään", "47", help="Tapahtumia Helsingissä tänään (demo)")
    with col3:
        st.metric("Datapistettä analysoitu", "1,247", help="Demo-tilastotieto")
else:
    # Live mode - fetch real data
    with st.spinner("Haetaan tilastoja..."):
        alert_count, event_count = fetch_live_stats()

    with col1:
        if alert_count is not None:
            delta = None
            if alert_count > 0:
                delta = f"{alert_count} aktiivista"
            st.metric(
                "Aktiiviset häiriöt",
                alert_count,
                help="Tämänhetkiset HSL häiriöilmoitukset"
            )
        else:
            st.metric("Aktiiviset häiriöt", "–", help="Ei saatavilla")

    with col2:
        if event_count is not None:
            st.metric(
                "Tapahtumat tänään",
                event_count,
                help="Tapahtumia Helsingissä tänään (Linked Events)"
            )
        else:
            st.metric("Tapahtumat tänään", "–", help="Ei saatavilla")

    with col3:
        st.metric(
            "Data päivitetty",
            "2 min välein",
            help="Tilastot päivitetään automaattisesti"
        )

st.markdown("---")
st.caption("Routefy | MIT License | Data: Digitransit (HSL), Linked Events Helsinki (CC BY 4.0), Digitraffic")
