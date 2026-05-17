"""
Route reliability scoring logic.
Calculates a 0-100 score based on various penalty and bonus factors.
"""
from typing import Dict, List, Tuple, Any
from src.config import SCORING_CATEGORIES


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
        Tuple of (score, category, explanation)
    """
    base_score = 100
    penalties = []
    bonuses = []

    walk_distance = route.get("walk_distance_meters", 0)
    num_transfers = route.get("transfers", 0)

    # ── Alerts ───────────────────────────────────────────────────────────────
    active_alerts = _check_route_alerts(route, alerts)
    if active_alerts:
        # Store alert details on route for UI display
        route["matched_alerts"] = [
            {
                "title": a.get("title", "Häiriöilmoitus"),
                "description": a.get("description", ""),
                "severity": a.get("severity", "moderate")
            }
            for a in active_alerts
        ]
        for alert in active_alerts:
            if alert.get("severity") == "severe":
                base_score -= 35
                penalties.append("vakava häiriöilmoitus reitillä")
            else:
                base_score -= 20
                penalties.append("aktiivinen häiriöilmoitus")
    else:
        route["matched_alerts"] = []
        base_score += 5
        bonuses.append("ei häiriöilmoituksia")

    # ── Transfers ────────────────────────────────────────────────────────────
    if num_transfers == 0:
        # Only give direct route bonus if walk is reasonable
        if walk_distance <= 800:
            base_score += 8
            bonuses.append("suora reitti ilman vaihtoja")
        # No bonus if direct route requires excessive walking
    else:
        base_score -= 5 * num_transfers
        penalties.append(f"{num_transfers} vaihto{'a' if num_transfers > 1 else ''}")

    # ── Transfer margins ──────────────────────────────────────────────────────
    transfer_margins = route.get("transfer_margins", [])
    for margin_minutes in transfer_margins:
        if margin_minutes <= 1:
            base_score -= 40
            penalties.append(f"vaihtoaika {margin_minutes} min - lähes mahdoton!")
        elif margin_minutes <= 2:
            base_score -= 30
            penalties.append(f"vaihtoaika {margin_minutes} min - erittäin tiukka")
        elif margin_minutes < 4:
            base_score -= 20
            penalties.append(f"lyhyt vaihtoaika ({margin_minutes} min)")
        elif margin_minutes < 6:
            base_score -= 8
            penalties.append(f"niukka vaihtoaika ({margin_minutes} min)")
        elif margin_minutes > 10:
            base_score += 5
            bonuses.append("riittävä vaihtoaika")

    # ── Walking distance ──────────────────────────────────────────────────────
    # Scaled penalties - the longer the walk, the harsher the penalty
    if walk_distance > 2000:
        base_score -= 30
        penalties.append(f"erittäin pitkä kävelymatka ({walk_distance}m)")
    elif walk_distance > 1500:
        base_score -= 20
        penalties.append(f"pitkä kävelymatka ({walk_distance}m)")
    elif walk_distance > 800:
        base_score -= 10
        penalties.append(f"kävelyä {walk_distance}m")
    elif walk_distance > 500:
        base_score -= 5
        penalties.append(f"kävelyä {walk_distance}m")

    # ── Duration penalty ──────────────────────────────────────────────────────
    # Penalize routes that are significantly slower
    duration = route.get("duration_minutes", 0)
    if duration > 60:
        base_score -= 10
        penalties.append(f"pitkä matka-aika ({duration} min)")
    elif duration > 45:
        base_score -= 5
        penalties.append(f"kohtalainen matka-aika ({duration} min)")

    # ── Events at destination ─────────────────────────────────────────────────
    if nearby_events:
        destination_events = _check_destination_events(route, nearby_events)
        if destination_events:
            base_score -= 10
            event_name = destination_events[0].get("name", "tapahtuma")
            penalties.append(f"{event_name} määränpäässä - ruuhkariski")

    # ── Vehicle delays ────────────────────────────────────────────────────────
    max_delay = route.get("max_delay_minutes", 0)
    if max_delay > 10:
        base_score -= 25
        penalties.append(f"merkittävä myöhästyminen ({max_delay} min)")
    elif max_delay > 5:
        base_score -= 15
        penalties.append(f"kohtalainen myöhästyminen ({max_delay} min)")
    elif max_delay > 3:
        base_score -= 8
        penalties.append(f"pieni myöhästyminen ({max_delay} min)")
    elif max_delay == 0 and route.get("realtime_available"):
        base_score += 5
        bonuses.append("ajantasainen aikataulutieto")

    # ── Clamp ─────────────────────────────────────────────────────────────────
    final_score = max(0, min(100, base_score))
    category = _get_score_category(final_score)
    explanation = _generate_explanation(final_score, penalties, bonuses)

    return final_score, category, explanation


def _check_route_alerts(
    route: Dict[str, Any],
    alerts: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Check if any alerts actually affect this specific route.
    Matches by route line AND specific stop if available.
    """
    route_legs = route.get("legs", [])
    affected_alerts = []

    # Build sets of all route identifiers and stop IDs used in this journey
    route_gtfs_ids = set()
    route_short_names = set()
    stop_gtfs_ids = set()

    for leg in route_legs:
        if not leg or leg.get("mode") == "WALK":
            continue

        # Collect route identifiers
        leg_route = leg.get("route") or {}
        if leg_route.get("gtfsId"):
            route_gtfs_ids.add(leg_route["gtfsId"])
        if leg_route.get("shortName"):
            route_short_names.add(leg_route["shortName"])

        # Collect stop IDs from and to stops
        for stop_key in ["from", "to"]:
            stop = (leg.get(stop_key) or {}).get("stop") or {}
            if stop.get("gtfsId"):
                stop_gtfs_ids.add(stop["gtfsId"])

    # Check each alert
    for alert in alerts:
        alert_routes = alert.get("affected_routes", [])
        affected_stop = alert.get("affected_stop") or {}
        affected_stop_id = affected_stop.get("gtfsId", "")

        # Check if alert's route matches any route in our journey
        route_match = False
        for alert_route_id in alert_routes:
            if alert_route_id in route_gtfs_ids:
                route_match = True
                break
            for name in route_short_names:
                if name == alert_route_id or alert_route_id.endswith(f":{name}"):
                    route_match = True
                    break

        if not route_match:
            continue  # Alert is for a different line entirely

        # If alert has a specific stop, check if that stop is on our route
        if affected_stop_id:
            if affected_stop_id not in stop_gtfs_ids:
                continue  # Alert affects a stop we don't use

        # Alert is relevant to this route
        affected_alerts.append(alert)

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

    try:
        if isinstance(arrival_time, str):
            arrival_dt = datetime.fromisoformat(arrival_time.replace('Z', '+00:00'))
        else:
            arrival_dt = arrival_time
    except Exception:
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

                if start_dt <= arrival_dt <= end_dt:
                    conflicting_events.append(event)
            except Exception:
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
        penalty_text = ", ".join(penalties[:3])
        base += f" Huomioitavaa: {penalty_text}."

    if bonuses and score >= 75:
        bonus_text = ", ".join(bonuses[:2])
        base += f" Edut: {bonus_text}."

    return base
