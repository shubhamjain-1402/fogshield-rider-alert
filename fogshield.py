"""FogShield Rider Alert - Road Safety Hackathon 2027 (Theme 02).

Voice-first pre-ride fog alert for two-wheeler riders and pedestrians.
Turns live weather into a fog-risk level, a physics-based safe-speed cap
(stopping distance must fit inside visible road), a spoken Hinglish
warning, a rider checklist and a shareable group message.

Weather: Open-Meteo forecast API (free, no key). Standard library only.
AI assistance disclosed in README/SUBMISSION per event rules.
"""
from __future__ import annotations

import json
import math
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

PLACES = {
    "Agra": (27.1767, 78.0081), "Delhi": (28.6139, 77.2090),
    "Lucknow": (26.8467, 80.9462), "Kanpur": (26.4499, 80.3319),
    "Patna": (25.5941, 85.1376), "Jaipur": (26.9124, 75.7873),
    "Bhopal": (23.2599, 77.4126), "Ludhiana": (30.9010, 75.8573),
    "Varanasi": (25.3176, 82.9739), "Bareilly": (28.3670, 79.4304),
}
RIDERS = ["delivery rider", "milk collector", "early commuter",
          "security guard", "student", "pedestrian"]

# Wet-road friction and reaction time: conservative for fog + cold tyres.
MU_WET = 0.30
REACTION_S = 2.5  # fog + surprise pedestrian, not alert-driver 1.5s
G = 9.81


@dataclass
class Weather:
    temp_c: float
    humidity: float
    dewpoint_c: float
    wind_kmh: float
    visibility_m: float          # worst visibility in next 12 hours
    worst_hour: str = ""


@dataclass
class Alert:
    level: str                   # GREEN / YELLOW / ORANGE / RED
    safe_speed_kmh: int
    stopping_m_at_cap: float
    headline: str
    voice_text: str
    checklist: list[str] = field(default_factory=list)
    share_text: str = ""


def fetch_weather(lat: float, lon: float) -> Weather:
    params = {
        "latitude": lat, "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,dew_point_2m,wind_speed_10m",
        "hourly": "visibility",
        "forecast_days": 2, "timezone": "Asia/Kolkata",
    }
    url = "https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=15) as resp:
        data = json.load(resp)
    cur, hourly = data["current"], data["hourly"]
    vis = [(v, t) for v, t in zip(hourly["visibility"][:12], hourly["time"][:12])
           if v is not None]
    worst_v, worst_t = min(vis) if vis else (10000.0, "")
    return Weather(cur["temperature_2m"], cur["relative_humidity_2m"],
                   cur["dew_point_2m"], cur["wind_speed_10m"],
                   float(worst_v), worst_t[-5:] if worst_t else "")


def stopping_distance_m(speed_kmh: float) -> float:
    v = speed_kmh / 3.6
    return v * REACTION_S + v * v / (2 * MU_WET * G)


def safe_speed_kmh(visibility_m: float) -> int:
    """Fastest speed whose stopping distance fits in half the visibility.

    Half, not all: the hazard may be closing toward you (oncoming vehicle,
    pedestrian crossing), so you own only your half of the visible road.
    A visibility-band cap applies on top, because detection of an unlit
    person lags the meteorological visibility number.
    """
    budget = max(visibility_m * 0.5, 5.0)
    # Solve v^2/(2*mu*g) + 1.5v - budget = 0
    a = 1.0 / (2 * MU_WET * G)
    v = (-REACTION_S + math.sqrt(REACTION_S ** 2 + 4 * a * budget)) / (2 * a)
    kmh = int(v * 3.6 // 5) * 5
    band = 25 if visibility_m < 100 else 35 if visibility_m < 200 else \
        45 if visibility_m < 500 else 55 if visibility_m < 1000 else 60
    return max(10, min(band, kmh))


def risk_level(w: Weather) -> tuple[str, list[str]]:
    reasons, score = [], 0
    spread = w.temp_c - w.dewpoint_c
    if w.visibility_m < 100:
        score += 4; reasons.append(f"visibility under {w.visibility_m:.0f} metres")
    elif w.visibility_m < 200:
        score += 3; reasons.append(f"dense fog, visibility about {w.visibility_m:.0f} metres")
    elif w.visibility_m < 500:
        score += 2; reasons.append(f"thick fog, visibility about {w.visibility_m:.0f} metres")
    elif w.visibility_m < 1000:
        score += 1; reasons.append(f"fog, visibility about {w.visibility_m:.0f} metres")
    if spread <= 1.0 and w.wind_kmh < 6 and w.humidity >= 92:
        score += 1; reasons.append("air is saturated and calm, fog will thicken before dawn")
    elif spread <= 2.0 and w.wind_kmh < 8 and w.humidity >= 88:
        score += 1; reasons.append("fog likely to form before morning")
    level = "GREEN" if score == 0 else "YELLOW" if score == 1 else \
        "ORANGE" if score <= 3 else "RED"
    return level, reasons


CHECKLISTS = {
    "GREEN": ["Normal ride. Keep headlamp on in early morning haze.",
              "Reflective strip on jacket or bag helps others see you."],
    "YELLOW": ["Low beam on, never high beam in fog.",
               "Slow down near crossings and village entries.",
               "Wear something reflective or light-coloured."],
    "ORANGE": ["Delay the trip if you can; fog usually lifts after sunrise.",
               "Low beam + hazard awareness: no sudden braking.",
               "Reflective jacket/vest, helmet visor clean and slightly open.",
               "Double your following distance; expect unlit cycles and cattle.",
               "Pedestrians: walk facing traffic, carry a torch or phone light."],
    "RED": ["Do not set out unless it is an emergency. Wait for sunrise.",
            "If you must go: reflective vest, low beam, horn at every crossing.",
            "Ride at the edge line, never overtake, stop fully at junctions.",
            "Tell someone your route and expected arrival time.",
            "Pedestrians: stay off the carriageway; cross only where you can be seen."],
}


def build_alert(place: str, rider: str, w: Weather) -> Alert:
    level, reasons = risk_level(w)
    cap = safe_speed_kmh(w.visibility_m)
    why = "; ".join(reasons) if reasons else "clear conditions expected"
    if level == "RED":
        voice = (f"{place} mein ghana kohra hai. Visibility {w.visibility_m:.0f} meter "
                 f"se bhi kam ho sakti hai. Safar taal dein. Agar jaana hi pade, "
                 f"speed {cap} kilometre per hour se zyada bilkul nahi, reflective "
                 f"jacket pehnein aur low beam rakhein.")
        headline = f"RED: do not ride in {place} fog unless unavoidable"
    elif level == "ORANGE":
        voice = (f"{place} mein kohra ghana hoga. Speed {cap} kilometre per hour se "
                 f"neeche rakhein, low beam chalaiye, aur reflective kapde pehnein. "
                 f"Ho sake to suraj nikalne ke baad niklein.")
        headline = f"ORANGE: thick fog in {place}, cap speed at {cap} km/h"
    elif level == "YELLOW":
        voice = (f"{place} mein halka kohra ho sakta hai. Speed {cap} kilometre per "
                 f"hour ke andar rakhein aur low beam rakhein.")
        headline = f"YELLOW: fog patches in {place}, cap speed at {cap} km/h"
    else:
        voice = f"{place} mein mausam saaf hai. Surakshit safar karein."
        headline = f"GREEN: clear for a {rider} in {place}"
    share = (f"FogShield {place}: {level}. {why}. Safe speed cap {cap} km/h "
             f"(stopping distance {stopping_distance_m(cap):.0f} m on wet road). "
             f"Low beam, reflective gear, no overtaking in fog.")
    return Alert(level, cap, round(stopping_distance_m(cap), 1), headline,
                 voice, CHECKLISTS[level], share)


# Labelled demo scenario for the video/deck: fixed data, never passed off live.
DEMO_WEATHER = Weather(temp_c=7.0, humidity=97, dewpoint_c=6.6,
                       wind_kmh=3.0, visibility_m=60, worst_hour="05:00")
