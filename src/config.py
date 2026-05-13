"""
Configuration constants for Routefy application.
"""
import os
from typing import Dict

# API Endpoints
DIGITRANSIT_API_URL = os.getenv(
    "DIGITRANSIT_API_URL", 
    "https://api.digitransit.fi/routing/v1/routers/hsl/index/graphql"
)
DIGITRANSIT_API_KEY = os.getenv("DIGITRANSIT_API_KEY", "")

LINKED_EVENTS_API_URL = "http://api.hel.fi/linkedevents/v1"

# Demo Mode
DEMO_MODE = os.getenv("DEMO_MODE", "true").lower() == "true"

# Reliability Scoring Penalties
SCORING_PENALTIES: Dict[str, int] = {
    "active_alert": -20,
    "severe_alert": -35,
    "per_transfer": -5,
    "short_transfer_margin": -15,  # < 4 minutes
    "long_walk": -8,  # > 800m
    "very_long_walk": -15,  # > 1500m
    "event_at_destination": -10,
    "vehicle_delay_minor": -8,  # 3-5 min
    "vehicle_delay_moderate": -15,  # 5-10 min
    "vehicle_delay_major": -25,  # > 10 min
}

SCORING_BONUSES: Dict[str, int] = {
    "no_alerts": 5,
    "direct_route": 8,
    "long_transfer_margin": 5,  # > 10 minutes
    "realtime_confirmed": 5,
}

# Scoring Categories
SCORING_CATEGORIES = {
    (90, 100): "Erinomainen luotettavuus",
    (75, 89): "Hyvä luotettavuus",
    (60, 74): "Kohtalainen riski",
    (40, 59): "Suuri riski",
    (0, 39): "Vältä jos mahdollista",
}

# Sample Data Paths
SAMPLE_DATA_DIR = "data/sample"
SAMPLE_ROUTES_PATH = f"{SAMPLE_DATA_DIR}/routes_sample.json"
SAMPLE_EVENTS_PATH = f"{SAMPLE_DATA_DIR}/events_sample.json"
SAMPLE_ALERTS_PATH = f"{SAMPLE_DATA_DIR}/alerts_sample.json"