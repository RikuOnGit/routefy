"""
Linked Events API client for Helsinki event discovery.
Handles caching and demo mode fallback.
"""
import json
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import streamlit as st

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
        
        # TODO: Implement real Linked Events API call
        # For now, return demo data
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
        
        # TODO: Implement real Linked Events API call with location filter
        # For now, return demo data
        return _self._load_sample_events()
    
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