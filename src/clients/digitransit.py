"""
Digitransit API client for route planning and geocoding.
Handles caching and demo mode fallback.
"""
import json
import os
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime
import streamlit as st
import httpx

from src.config import (
    DIGITRANSIT_API_URL,
    DIGITRANSIT_API_KEY,
    DEMO_MODE,
    SAMPLE_ROUTES_PATH,
    SAMPLE_ALERTS_PATH
)


class DigitransitClient:
    """Client for interacting with Digitransit API."""
    
    def __init__(self):
        self.api_url = DIGITRANSIT_API_URL
        self.api_key = DIGITRANSIT_API_KEY
        self.demo_mode = DEMO_MODE
        self.headers = {
            "Content-Type": "application/json",
            "digitransit-subscription-key": self.api_key
        } if self.api_key else {"Content-Type": "application/json"}
    
    @st.cache_data(ttl=300)
    def geocode(_self, location_text: str) -> Optional[Tuple[float, float]]:
        """
        Convert location text to lat/lon coordinates.
        
        Args:
            location_text: Address or place name
            
        Returns:
            Tuple of (latitude, longitude) or None if not found
        """
        if _self.demo_mode:
            return _self._geocode_demo(location_text)
        
        try:
            # Use Digitransit's geocoding endpoint
            geocoding_url = "https://api.digitransit.fi/geocoding/v1/search"
            params = {
                "text": location_text,
                "size": 1,
                "boundary.rect.min_lat": 59.9,
                "boundary.rect.max_lat": 60.45,
                "boundary.rect.min_lon": 24.3,
                "boundary.rect.max_lon": 25.5,
            }
            
            with httpx.Client(timeout=5.0) as client:
                response = client.get(
                    geocoding_url,
                    params=params,
                    headers={"digitransit-subscription-key": _self.api_key} if _self.api_key else {}
                )
                
                if response.status_code == 200:
                    data = response.json()
                    features = data.get("features", [])
                    
                    if features:
                        coords = features[0]["geometry"]["coordinates"]
                        # GeoJSON is [lon, lat], we need (lat, lon)
                        return (coords[1], coords[0])
            
            # Fallback to demo geocoding
            return _self._geocode_demo(location_text)
            
        except Exception as e:
            # Fallback to demo geocoding
            return _self._geocode_demo(location_text)
    
    @st.cache_data(ttl=30)  # Short TTL so departure time changes take effect
    def get_routes(
        _self,
        origin: Tuple[float, float],
        destination: Tuple[float, float],
        departure_time: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Get route alternatives between origin and destination.
        
        Args:
            origin: (lat, lon) tuple for starting point
            destination: (lat, lon) tuple for end point
            departure_time: Desired departure time (default: now)
            
        Returns:
            List of route dictionaries
        """
        if _self.demo_mode:
            return _self._load_sample_routes()
        
        try:
            # Format time for API
            if departure_time is None:
                departure_time = datetime.now()
            
            time_str = departure_time.strftime("%H:%M:%S")
            date_str = departure_time.strftime("%Y-%m-%d")
            
            # GraphQL query for routing
            query = """
            query Plan($fromLat: Float!, $fromLon: Float!, $toLat: Float!, $toLon: Float!, $date: String!, $time: String!) {
              plan(
                from: {lat: $fromLat, lon: $fromLon}
                to: {lat: $toLat, lon: $toLon}
                date: $date
                time: $time
                numItineraries: 3
              ) {
                itineraries {
                  duration
                  walkDistance
                  legs {
                    mode
                    duration
                    distance
                    route {
                      shortName
                      gtfsId
                    }
                    from {
                      name
                      lat
                      lon
                      stop {
                        name
                        gtfsId
                        lat
                        lon
                      }
                    }
                    to {
                      name
                      lat
                      lon
                      stop {
                        name
                        gtfsId
                        lat
                        lon
                      }
                    }
                    legGeometry {
                      points
                      length
                    }
                    startTime
                    endTime
                    realTime
                  }
                }
              }
            }
            """
            
            variables = {
                "fromLat": origin[0],
                "fromLon": origin[1],
                "toLat": destination[0],
                "toLon": destination[1],
                "date": date_str,
                "time": time_str
            }
            
            with httpx.Client(timeout=15.0) as client:
                response = client.post(
                    _self.api_url,
                    json={"query": query, "variables": variables},
                    headers=_self.headers
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Check for GraphQL errors
                    if "errors" in data:
                        st.warning(f"API virhe, käytetään demotietoja")
                        return _self._load_sample_routes()
                    
                    itineraries = data.get("data", {}).get("plan", {}).get("itineraries", [])
                    
                    if itineraries:
                        return _self._parse_routes(itineraries)
                else:
                    st.warning(f"API ei vastaa, käytetään demotietoja")
            
            # Fallback to demo data
            return _self._load_sample_routes()
            
        except Exception as e:
            st.warning(f"Reittihaku epäonnistui, käytetään demotietoja")
            return _self._load_sample_routes()
    
    @st.cache_data(ttl=60)
    def get_alerts(_self) -> List[Dict[str, Any]]:
        """
        Get current service alerts from Digitransit.
        
        Returns:
            List of alert dictionaries
        """
        if _self.demo_mode:
            return _self._load_sample_alerts()
        
        try:
            # GraphQL query for alerts
            query = """
            query Alerts {
              alerts {
                alertHeaderText
                alertDescriptionText
                alertSeverityLevel
                effectiveStartDate
                effectiveEndDate
                route {
                  gtfsId
                  shortName
                }
                stop {
                  gtfsId
                  name
                }
              }
            }
            """
            
            with httpx.Client(timeout=10.0) as client:
                response = client.post(
                    _self.api_url,
                    json={"query": query},
                    headers=_self.headers
                )
                
                if response.status_code == 200:
                    data = response.json()
                    alerts = data.get("data", {}).get("alerts", [])
                    
                    if alerts:
                        return _self._parse_alerts(alerts)
            
            # Fallback to demo data
            return _self._load_sample_alerts()
            
        except Exception as e:
            st.warning(f"Alert fetch failed, using demo data: {str(e)}")
            return _self._load_sample_alerts()
    
    def _parse_routes(self, itineraries: List[Dict]) -> List[Dict[str, Any]]:
        """Parse Digitransit itineraries into our route format."""
        routes = []
        
        for idx, itin in enumerate(itineraries):
            # Count transfers (legs minus 1, excluding walks)
            transit_legs = [leg for leg in itin["legs"] if leg["mode"] != "WALK"]
            transfers = max(0, len(transit_legs) - 1)
            
            # Calculate transfer margins correctly
            # A transfer is: transit leg → (optional walk) → next transit leg
            # Margin = time from arriving on transit to boarding next transit
            transfer_margins = []
            transit_legs = [leg for leg in itin["legs"] if leg["mode"] != "WALK"]
            
            for i in range(len(transit_legs) - 1):
                current_transit = transit_legs[i]
                next_transit = transit_legs[i + 1]
                
                # Time between arriving on current transit and boarding next
                arrive_time = datetime.fromtimestamp(current_transit["endTime"] / 1000)
                depart_time = datetime.fromtimestamp(next_transit["startTime"] / 1000)
                margin_minutes = (depart_time - arrive_time).total_seconds() / 60
                
                if margin_minutes >= 0:  # Ignore negative margins (data errors)
                    transfer_margins.append(int(margin_minutes))
            
            # Extract modes with route numbers
            modes = []
            for leg in itin["legs"]:
                if leg["mode"] == "WALK":
                    continue
                
                # Map mode to Finnish
                mode_map = {
                    "BUS": "Bussi",
                    "TRAM": "Ratikka",
                    "SUBWAY": "Metro",
                    "RAIL": "Juna",
                    "FERRY": "Lautta"
                }
                
                mode_name = mode_map.get(leg["mode"], leg["mode"].capitalize())
                
                # Add route number if available
                if leg.get("route", {}).get("shortName"):
                    route_num = leg["route"]["shortName"]
                    mode_name = f"{mode_name} {route_num}"
                
                if mode_name not in modes:
                    modes.append(mode_name)
            
            route = {
                "id": f"route_{idx + 1}",
                "duration_minutes": int(itin["duration"] / 60),
                "transfers": transfers,
                "walk_distance_meters": int(itin["walkDistance"]),
                "modes": modes,
                "legs": itin["legs"],
                "transfer_margins": transfer_margins,
                "max_delay_minutes": 0,  # Would need real-time trip updates
                "realtime_available": any(leg.get("realTime") for leg in itin["legs"]),
                "departure_time": datetime.fromtimestamp(itin["legs"][0]["startTime"] / 1000).isoformat(),
                "arrival_time": datetime.fromtimestamp(itin["legs"][-1]["endTime"] / 1000).isoformat()
            }
            
            routes.append(route)
        
        return routes
    
    def _parse_alerts(self, alerts: List[Dict]) -> List[Dict[str, Any]]:
        """Parse Digitransit alerts into our format."""
        parsed_alerts = []
        
        for alert in alerts:
            # Determine severity
            severity = "moderate"
            severity_level = alert.get("alertSeverityLevel", "").upper()
            if "SEVERE" in severity_level or "WARNING" in severity_level:
                severity = "severe"
            elif "INFO" in severity_level:
                severity = "minor"
            
            # Get affected routes
            affected_routes = []
            if alert.get("route"):
                affected_routes.append(alert["route"]["gtfsId"])
            
            # Get affected stop if any
            affected_stop = None
            if alert.get("stop"):
                affected_stop = {
                    "gtfsId": alert["stop"].get("gtfsId", ""),
                    "name": alert["stop"].get("name", "")
                }
            
            parsed_alert = {
                "id": f"alert_{len(parsed_alerts) + 1}",
                "title": alert.get("alertHeaderText", "Service alert"),
                "description": alert.get("alertDescriptionText", ""),
                "severity": severity,
                "affected_routes": affected_routes,
                "affected_stop": affected_stop,
                "start_time": alert.get("effectiveStartDate"),
                "end_time": alert.get("effectiveEndDate"),
                "type": "service_alert",
                "status": "active"
            }
            
            parsed_alerts.append(parsed_alert)
        
        return parsed_alerts
    
    def _geocode_demo(self, location_text: str) -> Optional[Tuple[float, float]]:
        """Demo geocoding with hardcoded locations."""
        locations = {
            "otaniemi": (60.1872, 24.8309),
            "kilo": (60.1771, 24.7632),  # Kilo, Espoo
            "rautatientori": (60.1710, 24.9414),
            "helsinki": (60.1699, 24.9384),
            "helsinki central station": (60.1710, 24.9414),
            "leppävaara": (60.2190, 24.8100),
            "oodi": (60.1732, 24.9383),
            "kamppi": (60.1688, 24.9319),
            "hakaniemi": (60.1794, 24.9519),
            "pasila": (60.1987, 24.9339),
            "tavastia": (60.1794, 24.9294),
            "ateneum": (60.1707, 24.9444),
            "kansallisteatteri": (60.1742, 24.9394),
            "espoo": (60.2055, 24.6559),
            "tapiola": (60.1756, 24.8058),
        }
        
        location_lower = location_text.lower()
        for key, coords in locations.items():
            if key in location_lower:
                return coords
        
        # Default to Helsinki center
        return (60.1699, 24.9384)
    
    def _load_sample_routes(self) -> List[Dict[str, Any]]:
        """Load sample routes from JSON file."""
        try:
            with open(SAMPLE_ROUTES_PATH, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get("routes", [])
        except FileNotFoundError:
            st.warning(f"Sample routes file not found: {SAMPLE_ROUTES_PATH}")
            return []
        except json.JSONDecodeError as e:
            st.error(f"Error parsing sample routes: {e}")
            return []
    
    def _load_sample_alerts(self) -> List[Dict[str, Any]]:
        """Load sample alerts from JSON file."""
        try:
            with open(SAMPLE_ALERTS_PATH, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get("alerts", [])
        except FileNotFoundError:
            st.warning(f"Sample alerts file not found: {SAMPLE_ALERTS_PATH}")
            return []
        except json.JSONDecodeError as e:
            st.error(f"Error parsing sample alerts: {e}")
            return []
