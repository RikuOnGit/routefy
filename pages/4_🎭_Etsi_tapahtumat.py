"""
Etsi tapahtumat - Event Discovery page
Search and browse events in Helsinki with route planning integration.
"""
import streamlit as st
import json
from datetime import datetime, timedelta
from src.clients.event_client import EventClient
from src.config import SAMPLE_EVENTS_PATH

st.set_page_config(page_title="Etsi tapahtumat", page_icon="🎭", layout="wide")

# Initialize client
event_client = EventClient()


# Define display function BEFORE it's used
def _display_event_card(event: dict):
    """Display an event as a card."""
    with st.container():
        # Event image (if available)
        image_url = event.get("image_url")
        if image_url:
            st.image(image_url, use_column_width=True)
        
        # Event name
        event_name = event.get("name", "Nimetön tapahtuma")
        st.subheader(event_name)
        
        # Date and time
        start_time = event.get("start_time", "")
        if start_time:
            try:
                if isinstance(start_time, str):
                    dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                    formatted_date = dt.strftime("%d.%m.%Y")
                    formatted_time = dt.strftime("%H:%M")
                    st.caption(f"📅 {formatted_date} klo {formatted_time}")
                else:
                    st.caption(f"📅 {start_time}")
            except:
                st.caption(f"📅 {start_time}")
        
        # Location
        location_name = event.get("location_name", "")
        if location_name:
            st.caption(f"📍 {location_name}")
        
        # Description (truncated)
        description = event.get("description", "")
        if description:
            if len(description) > 150:
                st.markdown(f"{description[:150]}...")
            else:
                st.markdown(description)
        
        # Plan route button
        event_lat = event.get("latitude")
        event_lon = event.get("longitude")
        
        if event_lat and event_lon:
            button_key = f"route_{event.get('id', event_name.replace(' ', '_'))}"
            if st.button("🚍 Suunnittele reitti sinne", key=button_key, use_container_width=True):
                # Store event location in session state
                st.session_state.destination = location_name or event_name
                st.session_state.destination_lat = event_lat
                st.session_state.destination_lon = event_lon
                
                # Redirect to trip copilot
                st.switch_page("pages/1_🏠_Matkaopas.py")
        else:
            st.caption("⚠️ Sijaintitietoa ei saatavilla")
        
        st.markdown("---")


# Title
st.title("🎭 Etsi tapahtumia")
st.markdown("Löydä tapahtumia Helsingissä ja suunnittele reitti sinne")

# Search filters
col1, col2, col3 = st.columns(3)

with col1:
    keyword = st.text_input("🔍 Hae hakusanalla", placeholder="Esim. jazz, taide, urheilu...")

with col2:
    category = st.selectbox(
        "Kategoria",
        ["Kaikki", "Konsertti", "Näyttely", "Urheilu", "Markkinat", "Teatteri", "Perhe"]
    )

with col3:
    date_range = st.selectbox(
        "Milloin?",
        ["Tällä viikolla", "Tänään", "Tässä kuussa"],
        index=0  # Default to "Tällä viikolla"
    )

# Map date range to actual dates
now = datetime.now()
if date_range == "Tänään":
    start_date = now
    end_date = now + timedelta(days=1)
elif date_range == "Tällä viikolla":
    start_date = now
    end_date = now + timedelta(days=7)
else:  # This month
    start_date = now
    end_date = now + timedelta(days=30)

# Search button
search_clicked = st.button("🔍 Hae tapahtumia", type="primary", use_container_width=True)

# Search logic  
if search_clicked or True:  # Always show results
    # On initial page load, do a smart search to find current events
    if not search_clicked and not keyword:
        # Try broad search terms that usually have current events
        with st.spinner("Haetaan tämän päivän tapahtumia..."):
            category_filter = None if category == "Kaikki" else category.lower()
            
            # Try multiple broad searches and combine results
            found_events = []
            search_terms = ["Helsinki", "konsertti", "näyttely", "festivaali"]
            
            for term in search_terms:
                events = event_client.search(
                    keyword=term,
                    category=category_filter,
                    start_date=now,
                    end_date=now + timedelta(days=7)
                )
                # Add unique events only
                for event in events:
                    if event.get("id") not in [e.get("id") for e in found_events]:
                        found_events.append(event)
                        if len(found_events) >= 20:  # Got enough
                            break
                if len(found_events) >= 20:
                    break
            
            if found_events:
                st.info(f"ℹ️ Näytetään tämän viikon tapahtumia Helsingissä. Tarkenna hakua yllä.")
            else:
                # No current events found - show demo
                try:
                    with open(SAMPLE_EVENTS_PATH, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        found_events = data.get("events", [])
                    st.warning("⚠️ API:sta ei löytynyt tulevia tapahtumia. Näytetään esimerkkejä.")
                except:
                    found_events = []
    else:
        # User searched - use their specific search
        with st.spinner("Haetaan tapahtumia..."):
            category_filter = None if category == "Kaikki" else category.lower()
            
            actual_start = start_date
            actual_end = end_date if keyword else now + timedelta(days=30)
            
            found_events = event_client.search(
                keyword=keyword if keyword else None,
                category=category_filter,
                start_date=actual_start,
                end_date=actual_end
            )
    
    if not found_events:
        st.warning("🤷 Tapahtumia ei löytynyt näillä hakuehdoilla")
    else:
        st.success(f"✅ Löytyi {len(found_events)} tapahtumaa")
        
        # Display events in grid
        for i in range(0, len(found_events), 2):
            cols = st.columns(2)
            
            for j, col in enumerate(cols):
                if i + j < len(found_events):
                    event = found_events[i + j]
                    with col:
                        _display_event_card(event)

# Info
st.markdown("---")
st.caption("Tapahtumadata: Linked Events Helsinki (CC BY 4.0)")
