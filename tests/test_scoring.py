"""
Unit tests for route reliability scoring logic.
"""
import pytest
from datetime import datetime
from src.scoring import score_route


def test_route_with_no_alerts_high_score():
    """Test that a clean route gets a high score."""
    route = {
        "id": "test_route_1",
        "duration_minutes": 30,
        "transfers": 1,
        "transfer_margins": [8],
        "walk_distance_meters": 400,
        "max_delay_minutes": 0,
    }
    alerts = []
    nearby_events = []
    
    score, category, explanation = score_route(route, alerts, nearby_events)
    
    assert score >= 85, "Clean route should have high score"
    assert "Erinomainen" in category or "Hyvä" in category


def test_route_with_active_alert_penalized():
    """Test that active alerts reduce the score."""
    route = {
        "id": "test_route_2",
        "duration_minutes": 30,
        "transfers": 1,
        "transfer_margins": [8],
        "walk_distance_meters": 400,
        "max_delay_minutes": 0,
        "legs": [
            {"route_id": "HSL:550"}
        ]
    }
    alerts = [
        {
            "id": "alert_1",
            "affected_routes": ["HSL:550"],
            "severity": "moderate"
        }
    ]
    nearby_events = []
    
    score, category, explanation = score_route(route, alerts, nearby_events)
    
    assert score < 85, "Route with alert should have lower score"
    assert "häiriö" in explanation.lower()


def test_route_with_many_transfers_penalized():
    """Test that multiple transfers reduce the score."""
    route = {
        "id": "test_route_3",
        "duration_minutes": 45,
        "transfers": 3,
        "transfer_margins": [6, 7, 5],
        "walk_distance_meters": 600,
        "max_delay_minutes": 0,
    }
    alerts = []
    nearby_events = []
    
    score, category, explanation = score_route(route, alerts, nearby_events)
    
    assert score < 90, "Route with many transfers should have lower score"
    assert "3 vaihtoa" in explanation


def test_route_with_short_transfer_margin_penalized():
    """Test that short transfer margins reduce the score."""
    route = {
        "id": "test_route_4",
        "duration_minutes": 30,
        "transfers": 1,
        "transfer_margins": [2],  # Very short
        "walk_distance_meters": 400,
        "max_delay_minutes": 0,
    }
    alerts = []
    nearby_events = []
    
    score, category, explanation = score_route(route, alerts, nearby_events)
    
    assert score < 80, "Route with short transfer margin should have lower score"
    assert "lyhyt vaihtoaika" in explanation.lower()


def test_route_with_event_at_destination_penalized():
    """Test that events at destination reduce the score."""
    route = {
        "id": "test_route_5",
        "duration_minutes": 30,
        "transfers": 1,
        "transfer_margins": [8],
        "walk_distance_meters": 400,
        "max_delay_minutes": 0,
        "arrival_time": "2026-05-12T20:30:00+03:00"
    }
    alerts = []
    nearby_events = [
        {
            "name": "Jazz Concert",
            "start_time": "2026-05-12T20:00:00+03:00",
            "end_time": "2026-05-12T23:00:00+03:00"
        }
    ]
    
    score, category, explanation = score_route(route, alerts, nearby_events)
    
    assert score < 90, "Route arriving during event should have lower score"
    assert "ruuhka" in explanation.lower() or "tapahtuma" in explanation.lower()


def test_score_boundaries():
    """Test that scores stay within 0-100 range."""
    # Route with many penalties
    bad_route = {
        "id": "test_route_bad",
        "duration_minutes": 60,
        "transfers": 5,
        "transfer_margins": [2, 1, 3, 2, 1],
        "walk_distance_meters": 2000,
        "max_delay_minutes": 15,
        "legs": [{"route_id": "HSL:550"}]
    }
    bad_alerts = [
        {"affected_routes": ["HSL:550"], "severity": "severe"}
    ]
    
    score, _, _ = score_route(bad_route, bad_alerts, [])
    
    assert 0 <= score <= 100, "Score must be within 0-100 range"