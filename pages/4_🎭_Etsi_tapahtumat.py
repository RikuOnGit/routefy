"""
Etsi tapahtumat - Event Discovery page
Search and browse events in Helsinki with route planning integration.
"""
import streamlit as st
from datetime import datetime, timedelta
from src.clients.event_client import EventClient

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
        ["Tänään", "Tällä viikolla", "Tässä kuussa"]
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
if search_clicked or True:  # Always show results (demo mode)
    with st.spinner("Haetaan tapahtumia..."):
        # Map category to API format
        category_filter = None if category == "Kaikki" else category.lower()
        
        # Search events
        found_events = event_client.search(
            keyword=keyword if keyword else None,
            category=category_filter,
            start_date=start_date,
            end_date=end_date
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
