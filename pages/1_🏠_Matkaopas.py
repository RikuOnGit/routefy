"""
Matkaopas - Trip Copilot page
Main route planning interface with reliability scoring.
"""
import streamlit as st
from datetime import datetime, timedelta
from src.clients.digitransit import DigitransitClient
from src.clients.event_client import EventClient
from src.scoring import score_route

try:
    from streamlit_geolocation import streamlit_geolocation
    GEOLOCATION_AVAILABLE = True
except ImportError:
    GEOLOCATION_AVAILABLE = False

try:
    from streamlit_searchbox import st_searchbox
    SEARCHBOX_AVAILABLE = True
except ImportError:
    SEARCHBOX_AVAILABLE = False

st.set_page_config(page_title="Matkaopas", page_icon="🚍", layout="wide")

def search_locations(query: str) -> list:
    """Search locations using Digitransit geocoding API for autocomplete."""
    if not query or len(query) < 2:
        return []
    try:
        import httpx
        import os
        api_key = os.getenv("DIGITRANSIT_API_KEY", "")
        params = {
            "text": query,
            "size": 6,
            "boundary.rect.min_lat": 59.9,
            "boundary.rect.max_lat": 60.45,
            "boundary.rect.min_lon": 24.3,
            "boundary.rect.max_lon": 25.5,
            "lang": "fi"
        }
        headers = {"digitransit-subscription-key": api_key} if api_key else {}
        with httpx.Client(timeout=3.0) as client:
            response = client.get(
                "https://api.digitransit.fi/geocoding/v1/search",
                params=params,
                headers=headers
            )
            if response.status_code == 200:
                features = response.json().get("features", [])
                results = []
                for f in features:
                    props = f.get("properties", {})
                    label = props.get("label", "")
                    if label:
                        results.append(label)
                return results
    except Exception:
        pass
    return []

# Initialize clients
digitransit = DigitransitClient()
events = EventClient()


# Define display function BEFORE it's used
def _display_route_card(route: dict, is_recommended: bool = False):
    """Display a route as a card with full journey timeline."""
    score = route["reliability_score"]
    category = route["reliability_category"]
    explanation = route["reliability_explanation"]

    if score >= 90:
        emoji = "✅"
    elif score >= 75:
        emoji = "🟢"
    elif score >= 60:
        emoji = "🟡"
    elif score >= 40:
        emoji = "🔴"
    else:
        emoji = "❌"

    with st.container():
        # Header
        if is_recommended:
            st.markdown(f"**{emoji} {category}** (Pisteet: {score}/100)")
        else:
            st.markdown(f"{emoji} {category} (Pisteet: {score}/100)")

        # Parse departure and arrival times
        try:
            dep_dt = datetime.fromisoformat(route.get("departure_time", ""))
            arr_dt = datetime.fromisoformat(route.get("arrival_time", ""))
            dep_time = dep_dt.strftime("%H:%M")
            arr_time = arr_dt.strftime("%H:%M")
        except:
            dep_time = "--:--"
            arr_time = "--:--"

        # Summary row: departure → arrival → duration
        col_dep, col_arr, col_dur = st.columns(3)
        with col_dep:
            st.metric("🕐 Lähtee", dep_time)
        with col_arr:
            st.metric("🏁 Saapuu", arr_time)
        with col_dur:
            st.metric("⏱ Kesto", f"{route.get('duration_minutes', 0)} min")

        # Journey timeline
        legs = route.get("legs", [])
        if legs:
            st.markdown("**🗺 Matkan vaiheet:**")

            mode_emojis = {
                "BUS": "🚌", "TRAM": "🚃", "SUBWAY": "🚇",
                "RAIL": "🚆", "FERRY": "⛴️", "WALK": "🚶"
            }
            mode_names = {
                "BUS": "Bussi", "TRAM": "Ratikka", "SUBWAY": "Metro",
                "RAIL": "Juna", "FERRY": "Lautta", "WALK": "Kävely"
            }

            transfer_margins = route.get("transfer_margins", [])
            transfer_idx = 0
            prev_mode = None

            for leg in legs:
                if not leg or not isinstance(leg, dict):
                    continue

                mode = leg.get("mode", "WALK")
                icon = mode_emojis.get(mode, "🚌")
                name = mode_names.get(mode, mode)
                from_name = (leg.get("from") or {}).get("name", "")
                to_name = (leg.get("to") or {}).get("name", "")
                route_num = (leg.get("route") or {}).get("shortName", "")
                duration_min = int((leg.get("duration") or 0) / 60)

                try:
                    t_start = datetime.fromtimestamp(leg["startTime"] / 1000).strftime("%H:%M")
                    t_end = datetime.fromtimestamp(leg["endTime"] / 1000).strftime("%H:%M")
                except:
                    t_start = "--:--"
                    t_end = "--:--"

                # Show transfer margin warning between transit legs
                if mode != "WALK" and prev_mode not in (None, "WALK"):
                    if transfer_idx < len(transfer_margins):
                        margin = transfer_margins[transfer_idx]
                        transfer_idx += 1
                        if margin <= 1:
                            st.markdown(
                                f"&nbsp;&nbsp;&nbsp;🚨 *Vaihtoaika vain {margin} min - lähes mahdoton!*",
                                unsafe_allow_html=True
                            )
                        elif margin <= 2:
                            st.markdown(
                                f"&nbsp;&nbsp;&nbsp;🔴 *Vaihtoaika vain {margin} min - erittäin tiukka!*",
                                unsafe_allow_html=True
                            )
                        elif margin < 4:
                            st.markdown(
                                f"&nbsp;&nbsp;&nbsp;⚠️ *Vaihtoaika vain {margin} min - tiukka!*",
                                unsafe_allow_html=True
                            )
                        elif margin < 6:
                            st.markdown(
                                f"&nbsp;&nbsp;&nbsp;🟡 *Vaihtoaika {margin} min - niukka*",
                                unsafe_allow_html=True
                            )

                if mode == "WALK":
                    dist = int(leg.get("distance", 0))
                    st.markdown(
                        f"&nbsp;&nbsp;&nbsp;{icon} `{t_start}` Kävely {dist} m ({duration_min} min)",
                        unsafe_allow_html=True
                    )
                else:
                    st.markdown(
                        f"&nbsp;&nbsp;&nbsp;{icon} `{t_start}` **{name} {route_num}** — {from_name} → {to_name} *(saapuu {t_end})*",
                        unsafe_allow_html=True
                    )

                prev_mode = mode

        st.markdown("")

        # Stats row
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Vaihdot", route.get("transfers", 0))
        with col2:
            st.metric("Kävelyä yht.", f"{route.get('walk_distance_meters', 0)} m")

        # Explanation
        st.info(f"💡 {explanation}")

        # Show matched alerts if any
        matched_alerts = route.get("matched_alerts", [])
        if matched_alerts:
            for alert in matched_alerts:
                severity = alert.get("severity", "moderate")
                title = alert.get("title", "Häiriöilmoitus")
                description = alert.get("description", "")
                
                if severity == "severe":
                    icon = "🚨"
                else:
                    icon = "⚠️"
                
                if description:
                    st.warning(f"{icon} **{title}**\n\n{description}")
                else:
                    st.warning(f"{icon} **{title}**")

        # Map toggle
        show_map = st.checkbox(
            "🗺️ Näytä kartalla",
            key=f"map_check_{route.get('id', 'unknown')}"
        )

        if show_map:
            try:
                from streamlit_folium import folium_static
                from src.map_utils import create_route_map

                origin_coords = st.session_state.get("origin_coords")
                dest_coords = st.session_state.get("dest_coords")

                if origin_coords and dest_coords:
                    route_map = create_route_map(
                        origin=origin_coords,
                        destination=dest_coords,
                        route=route,
                        origin_name=st.session_state.get("origin_name", "Lähtö"),
                        destination_name=st.session_state.get("dest_name", "Määränpää"),
                        user_location=(
                            st.session_state.get("user_lat"),
                            st.session_state.get("user_lon")
                        ) if st.session_state.get("user_lat") else None
                    )
                    folium_static(route_map, width=700, height=400)
                else:
                    st.warning("Karttaa ei voida näyttää")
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

# Geolocation button
origin_prefill = st.session_state.get("origin_from_location", "")

if GEOLOCATION_AVAILABLE:
    with st.expander("📍 Käytä nykyistä sijaintiasi lähtöpisteenä", expanded=False):
        st.caption("Paina nappia, niin selain kysyy lupaa sijaintiin.")
        location = streamlit_geolocation()
        
        if location and location.get("latitude") and location.get("longitude"):
            lat = location["latitude"]
            lon = location["longitude"]
            st.success(f"✅ Sijainti löytyi: {lat:.4f}, {lon:.4f}")
            
            # Store coordinates in session state
            st.session_state.user_lat = lat
            st.session_state.user_lon = lon
            st.session_state.origin_from_location = f"{lat:.5f},{lon:.5f}"
            origin_prefill = st.session_state.origin_from_location

# Input form
col1, col2 = st.columns(2)

with col1:
    if SEARCHBOX_AVAILABLE:
        origin = st_searchbox(
            search_locations,
            label="Mistä? 📍",
            placeholder="Kirjoita osoite tai paikka...",
            key="origin_searchbox",
            default=origin_prefill if origin_prefill else None,
            clear_on_submit=False
        )
        # Fall back to text input value if searchbox returns None
        if not origin:
            origin = origin_prefill
    else:
        origin = st.text_input(
            "Mistä? 📍",
            value=origin_prefill,
            placeholder="Esim. Otaniemi"
        )

with col2:
    if SEARCHBOX_AVAILABLE:
        destination = st_searchbox(
            search_locations,
            label="Mihin? 📍",
            placeholder="Kirjoita osoite tai paikka...",
            key="destination_searchbox",
            default=destination_prefill if destination_prefill else None,
            clear_on_submit=False
        )
        if not destination:
            destination = destination_prefill
    else:
        destination = st.text_input(
            "Mihin? 📍",
            value=destination_prefill,
            placeholder="Esim. Rautatientori"
        )

col3, col4 = st.columns(2)

with col3:
    departure_date = st.date_input("Päivämäärä", datetime.now())

with col4:
    # Use session state to preserve time between reruns
    if "departure_time" not in st.session_state:
        st.session_state.departure_time = datetime.now().time().replace(second=0, microsecond=0)
    
    departure_time = st.time_input(
        "Lähtöaika",
        value=st.session_state.departure_time,
        step=60,
        key="time_input"
    )
    st.session_state.departure_time = departure_time

# Combine date and time
departure_datetime = datetime.combine(departure_date, departure_time).replace(second=0, microsecond=0)
st.caption(f"🕐 Haetaan reittejä lähtöajalle: **{departure_datetime.strftime('%d.%m.%Y %H:%M')}**")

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
            # Check if origin is a coordinate string from geolocation
            user_lat = st.session_state.get("user_lat")
            user_lon = st.session_state.get("user_lon")
            origin_is_coords = (
                user_lat and user_lon and
                origin == st.session_state.get("origin_from_location", "")
            )
            
            if origin_is_coords:
                origin_coords = (user_lat, user_lon)
            else:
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
    - 🚨 Vakava häiriö: -35 pistettä
    - 🔄 Jokainen vaihto: -5 pistettä
    - ⏱️ Lyhyt vaihtoaika (<4 min): -15 pistettä
    - 🚶 Kävelyä 500-800m: -5 pistettä
    - 🚶 Kävelyä 800-1500m: -10 pistettä
    - 🚶 Kävelyä 1500-2000m: -20 pistettä
    - 🚶 Kävelyä yli 2000m: -30 pistettä
    - ⏰ Matka-aika yli 45 min: -5 pistettä
    - ⏰ Matka-aika yli 60 min: -10 pistettä
    - 🎭 Tapahtuma määränpäässä: -10 pistettä

    **Bonukset:**
    - ✅ Ei häiriöilmoituksia: +5 pistettä
    - ➡️ Suora reitti alle 800m kävelyllä: +8 pistettä
    - ⏱️ Pitkä vaihtoaika (>10 min): +5 pistettä
    - 📡 Reaaliaikainen tieto: +5 pistettä

    **Kategoriat:**
    - ✅ 90-100: Erinomainen luotettavuus
    - 🟢 75-89: Hyvä luotettavuus
    - 🟡 60-74: Kohtalainen riski
    - 🔴 40-59: Suuri riski
    - ❌ 0-39: Vältä jos mahdollista
    """)
