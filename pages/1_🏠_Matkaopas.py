"""
Matkaopas - Trip Copilot page
Main route planning interface with reliability scoring.
"""
import streamlit as st
from datetime import datetime, timedelta
from src.clients.digitransit import DigitransitClient
from src.clients.event_client import EventClient
from src.scoring import score_route

st.set_page_config(page_title="Matkaopas", page_icon="🚍", layout="wide")

# Initialize clients
digitransit = DigitransitClient()
events = EventClient()


# Define display function BEFORE it's used
def _display_route_card(route: dict, is_recommended: bool = False):
    """Display a route as a card with reliability information."""
    score = route["reliability_score"]
    category = route["reliability_category"]
    explanation = route["reliability_explanation"]
    
    # Determine emoji based on score
    if score >= 90:
        emoji = "✅"
        color = "green"
    elif score >= 75:
        emoji = "🟢"
        color = "green"
    elif score >= 60:
        emoji = "🟡"
        color = "orange"
    elif score >= 40:
        emoji = "🔴"
        color = "red"
    else:
        emoji = "❌"
        color = "red"
    
    # Create card
    with st.container():
        if is_recommended:
            st.markdown(f"**{emoji} {category}** (Pisteet: {score}/100)")
        else:
            st.markdown(f"{emoji} {category} (Pisteet: {score}/100)")
        
        # Route details
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            duration = route.get("duration_minutes", 0)
            st.metric("Kesto", f"{duration} min")
        
        with col2:
            transfers = route.get("transfers", 0)
            st.metric("Vaihdot", transfers)
        
        with col3:
            walk_distance = route.get("walk_distance_meters", 0)
            st.metric("Kävelyä", f"{walk_distance} m")
        
        with col4:
            delay = route.get("max_delay_minutes", 0)
            if delay > 0:
                st.metric("Myöhästyminen", f"+{delay} min", delta=f"-{delay}")
            else:
                st.metric("Myöhästyminen", "Ei tietoa")
        
        # Explanation
        st.info(f"💡 {explanation}")
        
        # Route legs summary
        modes = route.get("modes", [])
        if modes:
            modes_text = " → ".join(modes)
            st.caption(f"🚦 Kulkutavat: {modes_text}")
        
        # Show map with checkbox (doesn't cause reload)
        show_map = st.checkbox(
            "🗺️ Näytä kartalla",
            key=f"map_check_{route.get('id', 'unknown')}"
        )
        
        if show_map:
            try:
                from streamlit_folium import folium_static
                from src.map_utils import create_route_map
                
                # Get coordinates from session state
                origin_coords = st.session_state.get("origin_coords")
                dest_coords = st.session_state.get("dest_coords")
                
                if origin_coords and dest_coords:
                    route_map = create_route_map(
                        origin=origin_coords,
                        destination=dest_coords,
                        route=route,
                        origin_name=st.session_state.get("origin_name", "Lähtö"),
                        destination_name=st.session_state.get("dest_name", "Määränpää")
                    )
                    folium_static(route_map, width=700, height=400)
                else:
                    st.warning("Karttaa ei voida näyttää - koordinaatit puuttuvat")
            except Exception as e:
                st.error(f"Kartan näyttäminen epäonnistui: {str(e)}")
        
        st.markdown("---")


# Title
st.title("🚍 Matkaopas")
st.markdown("Etsi luotettavin reitti tällä hetkellä")

# Check if coming from event discovery
if "destination" in st.session_state and "destination_lat" in st.session_state:
    destination_prefill = st.session_state.destination
else:
    destination_prefill = ""

# Input form
col1, col2 = st.columns(2)

with col1:
    origin = st.text_input("Mistä? 📍", placeholder="Esim. Otaniemi")

with col2:
    destination = st.text_input(
        "Mihin? 📍", 
        value=destination_prefill,
        placeholder="Esim. Rautatientori"
    )

col3, col4 = st.columns(2)

with col3:
    departure_date = st.date_input("Päivämäärä", datetime.now())

with col4:
    departure_time = st.time_input("Lähtöaika", datetime.now().time())

# Combine date and time
departure_datetime = datetime.combine(departure_date, departure_time)

# Search button
search_clicked = st.button("🔍 Hae reittejä", type="primary", use_container_width=True)

# Search logic
if search_clicked:
    if not origin or not destination:
        st.warning("⚠️ Syötä sekä lähtö- että määränpääpiste")
        # Don't clear session state - let user fix the missing field
    else:
        # Clear session state only when we start a successful search
        if "destination" in st.session_state:
            del st.session_state.destination
            del st.session_state.destination_lat
            del st.session_state.destination_lon
        
        with st.spinner("Etsitään reittejä..."):
            # Geocode locations
            origin_coords = digitransit.geocode(origin)
            dest_coords = digitransit.geocode(destination)
            
            if not origin_coords or not dest_coords:
                st.error("❌ Sijainteja ei löytynyt. Yritä eri hakusanoja.")
            else:
                # Save coordinates in session state for map display
                st.session_state.origin_coords = origin_coords
                st.session_state.dest_coords = dest_coords
                st.session_state.origin_name = origin
                st.session_state.dest_name = destination
                
                # Get routes
                routes = digitransit.get_routes(
                    origin_coords, 
                    dest_coords, 
                    departure_datetime
                )
                
                # Get alerts
                alerts = digitransit.get_alerts()
                
                # Get nearby events at destination
                nearby_events = events.get_nearby_events(
                    dest_coords[0], 
                    dest_coords[1], 
                    radius_km=1.0
                )
                
                if not routes:
                    st.warning("🤷 Reittejä ei löytynyt")
                else:
                    # Score all routes
                    scored_routes = []
                    for route in routes:
                        score, category, explanation = score_route(
                            route, alerts, nearby_events
                        )
                        route["reliability_score"] = score
                        route["reliability_category"] = category
                        route["reliability_explanation"] = explanation
                        scored_routes.append(route)
                    
                    # Sort by score (highest first)
                    scored_routes.sort(key=lambda r: r["reliability_score"], reverse=True)
                    
                    # Save to session state so results persist across reruns
                    st.session_state.scored_routes = scored_routes

# Display results from session state (outside search_clicked block)
if "scored_routes" in st.session_state and st.session_state.scored_routes:
    scored_routes = st.session_state.scored_routes
    st.success(f"✅ Löytyi {len(scored_routes)} reittiä")
    
    # Display recommendation
    st.markdown("### 🏆 Suositeltu reitti")
    best_route = scored_routes[0]
    
    _display_route_card(best_route, is_recommended=True)
    
    # Display alternatives
    if len(scored_routes) > 1:
        st.markdown("### 🔄 Vaihtoehtoiset reitit")
        for route in scored_routes[1:]:
            _display_route_card(route, is_recommended=False)


# Info section
with st.expander("ℹ️ Miten luotettavuuspisteet lasketaan?"):
    st.markdown("""
    **Luotettavuuspisteet (0-100) perustuvat:**
    
    **Vähennykset:**
    - 🚨 Aktiivinen häiriöilmoitus: -20 pistettä
    - 🔄 Jokainen vaihto: -5 pistettä
    - ⏱️ Lyhyt vaihtoaika (<4 min): -15 pistettä
    - 🚶 Pitkä kävelymatka (>800m): -8 pistettä
    - 🎭 Tapahtuma määränpäässä: -10 pistettä
    - ⏰ Myöhästymiset: -8 to -25 pistettä
    
    **Bonukset:**
    - ✅ Ei häiriöilmoituksia: +5 pistettä
    - ➡️ Suora reitti (ei vaihtoja): +8 pistettä
    - ⏱️ Pitkä vaihtoaika (>10 min): +5 pistettä
    
    **Kategoriat:**
    - ✅ 90-100: Erinomainen luotettavuus
    - 🟢 75-89: Hyvä luotettavuus
    - 🟡 60-74: Kohtalainen riski
    - 🔴 40-59: Suuri riski
    - ❌ 0-39: Vältä jos mahdollista
    """)
