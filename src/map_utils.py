"""
Map visualization utilities for route display.
Uses Folium to create interactive Leaflet maps.
Decodes real route geometry from Digitransit API.
"""
import folium
import polyline as pl
from typing import List, Dict, Tuple, Any


MODE_NAMES = {
    "BUS": "Bussi",
    "TRAM": "Ratikka",
    "SUBWAY": "Metro",
    "RAIL": "Juna",
    "FERRY": "Lautta",
    "WALK": "Kävely"
}

MODE_COLORS = {
    "BUS": ("blue", 4, 0.85),
    "TRAM": ("green", 4, 0.85),
    "SUBWAY": ("darkorange", 5, 0.9),
    "RAIL": ("purple", 5, 0.9),
    "FERRY": ("cadetblue", 4, 0.85),
    "WALK": ("#009688", 3, 0.85)  # Teal - visible but distinct from transit
}


def decode_geometry(encoded: str) -> List[Tuple[float, float]]:
    """
    Decode Google encoded polyline string to list of (lat, lon) tuples.
    
    Args:
        encoded: Encoded polyline string from Digitransit API
        
    Returns:
        List of (lat, lon) coordinate tuples
    """
    try:
        return pl.decode(encoded)
    except Exception:
        return []


def create_route_map(
    origin: Tuple[float, float],
    destination: Tuple[float, float],
    route: Dict[str, Any],
    origin_name: str = "Lähtöpaikka",
    destination_name: str = "Määränpää",
    user_location: Tuple[float, float] = None
) -> folium.Map:
    """
    Create an interactive map showing the actual route path with real geometry.
    Uses legGeometry from Digitransit API for accurate paths.
    """
    center_lat = (origin[0] + destination[0]) / 2
    center_lon = (origin[1] + destination[1]) / 2

    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=13,
        tiles="OpenStreetMap"
    )

    # Show user's real location as a pulsing blue dot if available
    if user_location and user_location[0] and user_location[1]:
        folium.CircleMarker(
            location=[user_location[0], user_location[1]],
            radius=10,
            popup="📍 Sijaintisi",
            tooltip="Sijaintisi",
            color="white",
            fill=True,
            fillColor="#2196F3",
            fillOpacity=0.9,
            weight=3
        ).add_to(m)
        # Outer ring for visibility
        folium.CircleMarker(
            location=[user_location[0], user_location[1]],
            radius=18,
            color="#2196F3",
            fill=False,
            opacity=0.4,
            weight=2
        ).add_to(m)

    # Origin marker
    folium.Marker(
        location=origin,
        popup=f"<b>{origin_name}</b>",
        tooltip=origin_name,
        icon=folium.Icon(color="blue", icon="play", prefix="fa")
    ).add_to(m)

    # Destination marker
    folium.Marker(
        location=destination,
        popup=f"<b>{destination_name}</b>",
        tooltip=destination_name,
        icon=folium.Icon(color="red", icon="flag-checkered", prefix="fa")
    ).add_to(m)

    # Process legs
    legs = route.get("legs") or []
    all_coords = [origin, destination]

    for leg in legs:
        if not leg or not isinstance(leg, dict):
            continue

        mode = leg.get("mode") or "WALK"
        from_stop = leg.get("from") or {}
        to_stop = leg.get("to") or {}
        from_name = from_stop.get("name") or ""
        to_name = to_stop.get("name") or ""
        route_num = (leg.get("route") or {}).get("shortName") or ""
        duration_min = int((leg.get("duration") or 0) / 60)
        mode_name = MODE_NAMES.get(mode, mode)
        color, weight, opacity = MODE_COLORS.get(mode, ("gray", 3, 0.6))

        # Try to get real geometry from API
        geometry = leg.get("legGeometry") or {}
        encoded_points = geometry.get("points")
        
        if encoded_points:
            # Use real route geometry (actual street/track path)
            coords = decode_geometry(encoded_points)
        else:
            # Fallback: straight line between from/to
            from_lat = from_stop.get("lat")
            from_lon = from_stop.get("lon")
            to_lat = to_stop.get("lat")
            to_lon = to_stop.get("lon")
            
            if from_lat and from_lon and to_lat and to_lon:
                coords = [(from_lat, from_lon), (to_lat, to_lon)]
            else:
                continue

        if not coords:
            continue

        all_coords.extend(coords)

        # Build popup
        if mode == "WALK":
            popup_text = f"🚶 Kävely {duration_min} min"
        else:
            popup_text = f"<b>{mode_name} {route_num}</b><br>{from_name} → {to_name}<br>⏱ {duration_min} min"

        # Draw the leg path
        if mode == "WALK":
            folium.PolyLine(
                locations=coords,
                color=color,
                weight=weight,
                opacity=opacity,
                popup=popup_text,
                dash_array="6 8"
            ).add_to(m)
        else:
            folium.PolyLine(
                locations=coords,
                color=color,
                weight=weight,
                opacity=opacity,
                popup=popup_text
            ).add_to(m)

            # Board stop marker
            if from_name and coords:
                folium.CircleMarker(
                    location=coords[0],
                    radius=7,
                    popup=f"<b>🚏 {from_name}</b><br>{mode_name} {route_num}",
                    tooltip=from_name,
                    color="white",
                    fill=True,
                    fillColor=color,
                    fillOpacity=0.95,
                    weight=2
                ).add_to(m)

            # Exit stop marker
            if to_name and coords:
                folium.CircleMarker(
                    location=coords[-1],
                    radius=7,
                    popup=f"<b>🚏 {to_name}</b><br>{mode_name} {route_num}",
                    tooltip=to_name,
                    color="white",
                    fill=True,
                    fillColor=color,
                    fillOpacity=0.95,
                    weight=2
                ).add_to(m)

    # Fit map to show full route
    if len(all_coords) > 2:
        m.fit_bounds(all_coords)

    return m


def create_event_map(
    events: List[Dict[str, Any]],
    center: Tuple[float, float] = (60.1699, 24.9384)
) -> folium.Map:
    """Create a map showing event locations."""
    m = folium.Map(location=center, zoom_start=12, tiles="OpenStreetMap")

    for event in events:
        lat = event.get("latitude")
        lon = event.get("longitude")
        if not lat or not lon:
            continue

        name = event.get("name") or "Tapahtuma"
        location_name = event.get("location_name") or ""
        start_time = event.get("start_time") or ""

        popup_html = f"""
        <div style="width:200px">
            <b>{name}</b><br>
            📍 {location_name}<br>
            📅 {start_time[:10] if start_time else ''}
        </div>
        """

        folium.Marker(
            location=[lat, lon],
            popup=folium.Popup(popup_html, max_width=250),
            tooltip=name,
            icon=folium.Icon(color="purple", icon="calendar", prefix="fa")
        ).add_to(m)

    return m
