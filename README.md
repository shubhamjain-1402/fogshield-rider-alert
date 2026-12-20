# FogShield Rider Alert 🌫️

**Road Safety Hackathon 2027 (IIT Madras CoERS) · Theme 02 — Protecting
Two-Wheeler Riders and Pedestrians · Solo: Shubham Jain, VIT Bhopal**

A voice-first pre-ride fog alert. Pick a place before you set out and
FogShield turns live weather into:

- a **GREEN / YELLOW / ORANGE / RED** fog-risk level,
- a **safe-speed cap from braking physics** — the fastest speed whose
  stopping distance (2.5 s fog reaction time + wet-road braking,
  μ = 0.30) fits inside *half* the visible road, because the hazard may
  be closing toward you,
- a **spoken Hindi/Hinglish warning** (browser speech synthesis),
- a rider/pedestrian checklist, and a shareable message for rider groups.

Why: two-wheeler occupants and pedestrians are the majority of India's
road deaths, and dense winter fog on unlit north-Indian roads drops
visibility below safe braking distance with no warning to the people
most exposed — delivery riders, milk collectors, guards, early commuters.

## Run it

```bash
python3 app.py          # http://localhost:8766
python3 run_tests.py    # 6/6 tests, no dependencies
```

Python 3.10+ standard library only. Live weather from the Open-Meteo
forecast API (free, no key). The RED button is a fixed, clearly labelled
demo scenario — never presented as live data. If live weather is
unavailable, the app says so instead of faking it.

## How the risk level works

- Visibility bands (<100 m / <200 m / <500 m / <1000 m) drive the score.
- Fog-formation detection: when temperature is within ~1–2 °C of the
  dew point, humidity is high and wind is calm, fog is flagged *before*
  visibility collapses — that is the pre-ride warning window.
- Speed cap table from the model: 50 m visibility → 20 km/h,
  100 m → 35 km/h, 200 m → 45 km/h, 500 m → 55 km/h.

## Honesty / disclosure

Built for this hackathon with AI assistance, disclosed here and in the
submission. Original code written for this brief. No live deployment is
claimed; it runs locally and is designed for near-zero-cost static /
small-server hosting by rider unions, delivery fleets or panchayats.
