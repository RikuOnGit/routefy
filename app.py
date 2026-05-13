"""
Routefy - Route reliability and event discovery for Helsinki
Main Streamlit application with page navigation and demo mode toggle.
"""
import streamlit as st
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="Routefy",
    page_icon="🚍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Sidebar
with st.sidebar:
    st.title("🚍 Routefy")
    st.markdown("Reittien luotettavuus + tapahtumahaku")
    
    # Demo mode indicator
    demo_mode = os.getenv("DEMO_MODE", "true").lower() == "true"
    if demo_mode:
        st.info("📦 Demotila aktiivinen")
    else:
        st.success("🔴 Reaaliaikainen tila")
    
    st.markdown("---")
    
    st.markdown("""
    ### Navigoi
    - 🏠 **Matkaopas** - Etsi luotettavin reitti
    - 🎭 **Etsi tapahtumat** - Löydä tapahtumia
    
    ### Tietoa
    Datalähteet:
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

# Quick stats (demo data)
col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Aktiiviset häiriöt", "2", help="Tämänhetkiset häiriöilmoitukset")

with col2:
    st.metric("Tapahtumat tänään", "47", help="Tapahtumia Helsingissä tänään")

with col3:
    st.metric("Reittejä analysoitu", "1,247", help="Demo-tilastotieto")

st.markdown("---")
st.caption("Routefy | MIT License | Data: Digitransit (HSL), Linked Events Helsinki (CC BY 4.0), Digitraffic")
