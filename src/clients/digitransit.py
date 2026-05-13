"""
Digitransit API client for route planning and geocoding.
Handles caching and demo mode fallback.
"""
import json
import os
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime
import streamlit as st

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
        
        # TODO: Implement real Digitransit geocoding API call
        # For now, return demo data
        return _self._geocode_demo(location_text)
    
    @st.cache_data(ttl=60)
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
        
        # TODO: Implement real Digitransit routing API call
        # For now, return demo data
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
        
        # TODO: Implement real GTFS-RT alerts API call
        # For now, return demo data
        return _self._load_sample_alerts()
    
    def _geocode_demo(self, location_text: str) -> Optional[Tuple[float, float]]:
        """Demo geocoding with hardcoded locations."""
        locations = {
            "otaniemi": (60.1872, 24.8309),
            "rautatientori": (60.1710, 24.9414),
            "helsinki": (60.1699, 24.9384),
            "helsinki central station": (60.1710, 24.9414),
            "leppävaara": (60.2190, 24.8100),
            "oodi": (60.1732, 24.9383),
            "kamppi": (60.1688, 24.9319),
            "hakaniemi": (60.1794, 24.9519),
            "pasila": (60.1987, 24.9339),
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