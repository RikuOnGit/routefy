"""
Linked Events API client for Helsinki event discovery.
Handles caching and demo mode fallback.
"""
import json
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import streamlit as st
import httpx

from src.config import (
    LINKED_EVENTS_API_URL,
    DEMO_MODE,
    SAMPLE_EVENTS_PATH
)


class EventClient:
    """Client for interacting with Linked Events Helsinki API."""
    
    def __init__(self):
        self.api_url = LINKED_EVENTS_API_URL
        self.demo_mode = DEMO_MODE
    
    @st.cache_data(ttl=3600)
    def search(
        _self,
        keyword: Optional[str] = None,
        category: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for events with filters.
        
        Args:
            keyword: Search keyword
            category: Event category
            start_date: Start of date range
            end_date: End of date range
            
        Returns:
            List of event dictionaries
        """
        if _self.demo_mode:
            return _self._load_sample_events()
        
        try:
            # Build query parameters
            now = datetime.now()
            
            params = {
                "page_size": 50,
                "sort": "start_time"
            }
            
            # Add date filters - use simple date format
            if start_date:
                params["start"] = start_date.strftime("%Y-%m-%d")
            else:
                params["start"] = now.strftime("%Y-%m-%d")
            
            if end_date:
                params["end"] = end_date.strftime("%Y-%m-%d")
            else:
                # Default to 30 days from now
                params["end"] = (now + timedelta(days=30)).strftime("%Y-%m-%d")
            
            if keyword:
                params["text"] = keyword
            
            # Map category to Linked Events keywords
            if category:
                category_mapping = {
                    "konsertti": "yso:p11185",  # Music
                    "näyttely": "yso:p5121",    # Exhibition
                    "urheilu": "yso:p965",      # Sports
                    "markkinat": "yso:p8113",   # Markets
                    "teatteri": "yso:p2625",    # Theater
                    "perhe": "yso:p4354"        # Children
                }
                
                keyword_id = category_mapping.get(category.lower())
                if keyword_id:
                    params["keyword"] = keyword_id
            
            # Make API request
            with httpx.Client(timeout=10.0) as client:
                response = client.get(
                    f"{_self.api_url}/event/",
                    params=params
                )
                
                if response.status_code == 200:
                    data = response.json()
                    events = data.get("data", [])
                    
                    if events:
                        parsed = _self._parse_events(events)
                        
                        # CRITICAL: Filter out old events client-side (API ignores date filter)
                        now = datetime.now()
                        filtered = []
                        
                        for event in parsed:
                            event_start = event.get("start_time")
                            if not event_start:
                                continue
                                
                            try:
                                # Parse the datetime string
                                if isinstance(event_start, str):
                                    # Remove timezone info and parse
                                    event_start_clean = event_start.replace('Z', '').replace('+00:00', '')
                                    start_dt = datetime.fromisoformat(event_start_clean)
                                else:
                                    start_dt = event_start
                                
                                # Compare just the date part (ignore time)
                                if start_dt.date() >= now.date():
                                    filtered.append(event)
                                    
                            except Exception:
                                # If we can't parse, skip this event
                                continue
                        
                        return filtered
            
            # Fallback to demo data if API returns nothing useful
            st.info("ℹ️ API:sta ei löytynyt tulevia tapahtumia, näytetään esimerkkitapahtumat")
            return _self._load_sample_events()
            
        except Exception as e:
            st.warning(f"Tapahtumahaku epäonnistui, käytetään esimerkkitietoja")
            return _self._load_sample_events()
    
    @st.cache_data(ttl=3600)
    def get_nearby_events(
        _self,
        lat: float,
        lon: float,
        radius_km: float = 1.0
    ) -> List[Dict[str, Any]]:
        """
        Get events near a location.
        
        Args:
            lat: Latitude
            lon: Longitude
            radius_km: Search radius in kilometers
            
        Returns:
            List of event dictionaries within radius
        """
        if _self.demo_mode:
            # In demo mode, return all sample events
            return _self._load_sample_events()
        
        try:
            # Linked Events API doesn't support direct radius search well
            # Instead, we fetch recent events and filter by distance
            params = {
                "language": "fi",
                "page_size": 50,
                "start": datetime.now().isoformat(),
                "end": (datetime.now() + timedelta(days=7)).isoformat()
            }
            
            with httpx.Client(timeout=10.0) as client:
                response = client.get(
                    f"{_self.api_url}/event/",
                    params=params
                )
                
                if response.status_code == 200:
                    data = response.json()
                    events = data.get("data", [])
                    
                    if events:
                        parsed_events = _self._parse_events(events)
                        
                        # Filter by distance
                        nearby = []
                        for event in parsed_events:
                            if event.get("latitude") and event.get("longitude"):
                                distance = _self._haversine_distance(
                                    lat, lon,
                                    event["latitude"], event["longitude"]
                                )
                                if distance <= radius_km:
                                    nearby.append(event)
                        
                        return nearby[:10]  # Limit to 10 nearby events
            
            # Fallback to demo data
            return _self._load_sample_events()
            
        except Exception as e:
            st.warning(f"Nearby events search failed, using demo data: {str(e)}")
            return _self._load_sample_events()
    
    def _parse_events(self, events: List[Dict]) -> List[Dict[str, Any]]:
        """Parse Linked Events data into our format."""
        parsed_events = []
        
        for event in events:
            # Extract basic info with proper null checks
            event_id = event.get("id", "")
            
            name_obj = event.get("name")
            name = name_obj.get("fi", "Nimetön tapahtuma") if isinstance(name_obj, dict) else "Nimetön tapahtuma"
            
            desc_obj = event.get("description")
            description = desc_obj.get("fi", "") if isinstance(desc_obj, dict) else ""
            
            # Clean HTML from description
            if description:
                import re
                description = re.sub('<[^<]+?>', '', description)
            
            # Parse times
            start_time = event.get("start_time")
            end_time = event.get("end_time")
            
            # Extract location with null checks
            location = event.get("location")
            if not location or not isinstance(location, dict):
                location = {}
            
            location_name_obj = location.get("name")
            location_name = location_name_obj.get("fi", "") if isinstance(location_name_obj, dict) else ""
            
            address_obj = location.get("street_address")
            address = address_obj.get("fi", "") if isinstance(address_obj, dict) else ""
            
            # Get coordinates
            position = location.get("position") if location else None
            latitude = None
            longitude = None
            if position and isinstance(position, dict) and "coordinates" in position:
                # GeoJSON format: [longitude, latitude]
                coords = position.get("coordinates", [])
                if coords and len(coords) >= 2:
                    longitude = coords[0]
                    latitude = coords[1]
            
            # If no coordinates but we have a location name, try to geocode it
            # (This is optional - only works if we have a geocoding service)
            # For now, we'll leave it blank if coordinates aren't provided
            # In Phase 4, we could add geocoding fallback
            
            # Get image
            images = event.get("images", [])
            image_url = images[0].get("url") if images else None
            
            # Get organizer with null check
            provider_obj = event.get("provider")
            organizer = provider_obj.get("fi", "") if isinstance(provider_obj, dict) else ""
            
            # Get external link with null checks
            external_link = event.get("external_links", [])
            info_url_obj = event.get("info_url")
            info_url_fi = info_url_obj.get("fi", "") if isinstance(info_url_obj, dict) else ""
            url = external_link[0].get("link") if external_link and isinstance(external_link, list) else info_url_fi
            
            # Get offers (price info) with null checks
            offers = event.get("offers", [])
            if offers and isinstance(offers, list) and len(offers) > 0:
                offer_desc = offers[0].get("description")
                price = offer_desc.get("fi", "Hinta ei tiedossa") if isinstance(offer_desc, dict) else "Hinta ei tiedossa"
            else:
                price = "Ilmainen"
            
            parsed_event = {
                "id": event_id,
                "name": name,
                "description": description[:300] if description else "",  # Truncate
                "start_time": start_time,
                "end_time": end_time,
                "location_name": location_name,
                "address": address,
                "latitude": latitude,
                "longitude": longitude,
                "category": "tapahtuma",  # Generic, can be refined
                "image_url": image_url,
                "price": price,
                "organizer": organizer,
                "url": url
            }
            
            parsed_events.append(parsed_event)
        
        return parsed_events
    
    def _haversine_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two points in kilometers using Haversine formula."""
        from math import radians, sin, cos, sqrt, atan2
        
        R = 6371  # Earth radius in km
        
        lat1_rad = radians(lat1)
        lat2_rad = radians(lat2)
        delta_lat = radians(lat2 - lat1)
        delta_lon = radians(lon2 - lon1)
        
        a = sin(delta_lat/2)**2 + cos(lat1_rad) * cos(lat2_rad) * sin(delta_lon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        
        return R * c
    
    def _load_sample_events(self) -> List[Dict[str, Any]]:
        """Load sample events from JSON file."""
        try:
            with open(SAMPLE_EVENTS_PATH, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get("events", [])
        except FileNotFoundError:
            st.warning(f"Sample events file not found: {SAMPLE_EVENTS_PATH}")
            return []
        except json.JSONDecodeError as e:
            st.error(f"Error parsing sample events: {e}")
            return []
