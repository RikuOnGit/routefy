"""
Route reliability scoring logic.
Calculates a 0-100 score based on various penalty and bonus factors.
"""
from typing import Dict, List, Tuple, Any
from src.config import SCORING_PENALTIES, SCORING_BONUSES, SCORING_CATEGORIES


def score_route(
    route: Dict[str, Any],
    alerts: List[Dict[str, Any]],
    nearby_events: List[Dict[str, Any]]
) -> Tuple[int, str, str]:
    """
    Calculate reliability score for a route.
    
    Args:
        route: Route dictionary with duration, transfers, walking distance, etc.
        alerts: List of active service alerts
        nearby_events: List of events near destination
        
    Returns:
        Tuple of (score, category, explanation) where:
        - score: 0-100 reliability score
        - category: Finnish category string
        - explanation: Plain-language Finnish explanation
    """
    base_score = 100
    penalties = []
    bonuses = []
    
    # Check for active alerts affecting this route
    active_alerts = _check_route_alerts(route, alerts)
    if active_alerts:
        for alert in active_alerts:
            if alert.get("severity") == "severe":
                base_score += SCORING_PENALTIES["severe_alert"]
                penalties.append("vakava häiriöilmoitus reitillä")
            else:
                base_score += SCORING_PENALTIES["active_alert"]
                penalties.append("aktiivinen häiriöilmoitus")
    else:
        base_score += SCORING_BONUSES["no_alerts"]
        bonuses.append("ei häiriöilmoituksia")
    
    # Penalize for transfers
    num_transfers = route.get("transfers", 0)
    if num_transfers == 0:
        base_score += SCORING_BONUSES["direct_route"]
        bonuses.append("suora reitti ilman vaihtoja")
    else:
        base_score += SCORING_PENALTIES["per_transfer"] * num_transfers
        penalties.append(f"{num_transfers} vaihto{'a' if num_transfers > 1 else ''}")
    
    # Check transfer margins
    transfer_margins = route.get("transfer_margins", [])
    for margin_minutes in transfer_margins:
        if margin_minutes < 4:
            base_score += SCORING_PENALTIES["short_transfer_margin"]
            penalties.append(f"lyhyt vaihtoaika ({margin_minutes} min)")
        elif margin_minutes > 10:
            base_score += SCORING_BONUSES["long_transfer_margin"]
            bonuses.append("riittävä vaihtoaika")
    
    # Penalize for walking distance
    walk_distance = route.get("walk_distance_meters", 0)
    if walk_distance > 1500:
        base_score += SCORING_PENALTIES["very_long_walk"]
        penalties.append(f"pitkä kävelymatka ({walk_distance}m)")
    elif walk_distance > 800:
        base_score += SCORING_PENALTIES["long_walk"]
        penalties.append(f"kävelyä {walk_distance}m")
    
    # Check for events at destination
    if nearby_events:
        destination_events = _check_destination_events(route, nearby_events)
        if destination_events:
            base_score += SCORING_PENALTIES["event_at_destination"]
            event_name = destination_events[0].get("name", "tapahtuma")
            penalties.append(f"{event_name} määränpäässä - ruuhkariski")
    
    # Check vehicle delays
    max_delay = route.get("max_delay_minutes", 0)
    if max_delay > 10:
        base_score += SCORING_PENALTIES["vehicle_delay_major"]
        penalties.append(f"merkittävä myöhästyminen ({max_delay} min)")
    elif max_delay > 5:
        base_score += SCORING_PENALTIES["vehicle_delay_moderate"]
        penalties.append(f"kohtalainen myöhästyminen ({max_delay} min)")
    elif max_delay > 3:
        base_score += SCORING_PENALTIES["vehicle_delay_minor"]
        penalties.append(f"pieni myöhästyminen ({max_delay} min)")
    elif max_delay == 0:
        base_score += SCORING_BONUSES["realtime_confirmed"]
        bonuses.append("ajantasainen aikataulutieto")
    
    # Clamp score to 0-100 range
    final_score = max(0, min(100, base_score))
    
    # Determine category
    category = _get_score_category(final_score)
    
    # Generate explanation
    explanation = _generate_explanation(final_score, penalties, bonuses)
    
    return final_score, category, explanation


def _check_route_alerts(
    route: Dict[str, Any],
    alerts: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """Check if any alerts affect this route."""
    # Simplified: check if alert affects any leg in the route
    route_legs = route.get("legs", [])
    affected_alerts = []
    
    for alert in alerts:
        alert_routes = alert.get("affected_routes", [])
        for leg in route_legs:
            leg_route = leg.get("route_id", "")
            if leg_route in alert_routes:
                affected_alerts.append(alert)
                break
    
    return affected_alerts


def _check_destination_events(
    route: Dict[str, Any],
    nearby_events: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """Check if events coincide with arrival time."""
    from datetime import datetime
    
    arrival_time = route.get("arrival_time")
    if not arrival_time:
        return []
    
    # Parse arrival time
    try:
        if isinstance(arrival_time, str):
            arrival_dt = datetime.fromisoformat(arrival_time.replace('Z', '+00:00'))
        else:
            arrival_dt = arrival_time
    except:
        return []
    
    conflicting_events = []
    for event in nearby_events:
        event_start = event.get("start_time")
        event_end = event.get("end_time")
        
        if event_start and event_end:
            try:
                if isinstance(event_start, str):
                    start_dt = datetime.fromisoformat(event_start.replace('Z', '+00:00'))
                    end_dt = datetime.fromisoformat(event_end.replace('Z', '+00:00'))
                else:
                    start_dt = event_start
                    end_dt = event_end
                
                # Check if arrival is during event
                if start_dt <= arrival_dt <= end_dt:
                    conflicting_events.append(event)
            except:
                continue
    
    return conflicting_events


def _get_score_category(score: int) -> str:
    """Get Finnish category label for score."""
    for (min_score, max_score), category in SCORING_CATEGORIES.items():
        if min_score <= score <= max_score:
            return category
    return "Tuntematon"


def _generate_explanation(
    score: int,
    penalties: List[str],
    bonuses: List[str]
) -> str:
    """Generate plain-language Finnish explanation."""
    if score >= 90:
        base = "Erittäin luotettava reitti."
    elif score >= 75:
        base = "Hyvä reitti."
    elif score >= 60:
        base = "Reitti saattaa sisältää riskejä."
    elif score >= 40:
        base = "Reitti sisältää merkittäviä riskejä."
    else:
        base = "Reitti ei ole suositeltava."
    
    if penalties:
        penalty_text = ", ".join(penalties[:3])  # Max 3 penalties
        base += f" Huomioitavaa: {penalty_text}."
    
    if bonuses and score >= 75:
        bonus_text = ", ".join(bonuses[:2])  # Max 2 bonuses
        base += f" Edut: {bonus_text}."
    
    return base