"""FogShield web UI: python3 app.py  ->  http://localhost:8766"""
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
import html

from fogshield import PLACES, RIDERS, DEMO_WEATHER, build_alert, fetch_weather

COLOURS = {"GREEN": "#1a7f37", "YELLOW": "#9a6700",
           "ORANGE": "#bc4c00", "RED": "#cf222e"}


def page(place="Agra", rider="delivery rider", demo=False, error=""):
    alert_html = ""
    if error:
        alert_html = f"<p class=err>{html.escape(error)}</p>"
    elif place:
        try:
            w = DEMO_WEATHER if demo else fetch_weather(*PLACES[place])
            a = build_alert(place, rider, w)
            src = "DEMO DATA (fixed scenario, not live)" if demo else \
                "Live weather: Open-Meteo"
            items = "".join(f"<li>{html.escape(c)}</li>" for c in a.checklist)
            alert_html = f"""
            <section class=alert style="border-color:{COLOURS[a.level]}">
              <p class=src>{src} · worst visibility next 12h:
                 {w.visibility_m:.0f} m{(' around ' + w.worst_hour) if w.worst_hour else ''}</p>
              <h2 style="color:{COLOURS[a.level]}">{html.escape(a.headline)}</h2>
              <p class=cap>Safe speed cap: <b>{a.safe_speed_kmh} km/h</b>
                 (stopping distance {a.stopping_m_at_cap:.0f} m on a wet road,
                  inside half the visible road)</p>
              <button onclick="speak()">🔊 Suniye / Listen</button>
              <p id=voice>{html.escape(a.voice_text)}</p>
              <ul>{items}</ul>
              <p class=share>{html.escape(a.share_text)}</p>
            </section>"""
        except Exception as e:  # network down etc: say so, never fake live data
            alert_html = f"<p class=err>Live weather unavailable ({html.escape(str(e))}). Try the demo scenario.</p>"
    places = "".join(f"<option {'selected' if p == place else ''}>{p}</option>" for p in PLACES)
    riders = "".join(f"<option {'selected' if r == rider else ''}>{r}</option>" for r in RIDERS)
    return f"""<!doctype html><meta charset=utf-8>
<title>FogShield Rider Alert</title>
<style>body{{font-family:system-ui;max-width:640px;margin:2rem auto;padding:0 1rem}}
.alert{{border:3px solid;border-radius:12px;padding:1rem 1.2rem;margin-top:1rem}}
.cap{{font-size:1.15rem}} .src{{color:#555;font-size:.85rem}}
.share{{background:#f6f8fa;padding:.7rem;border-radius:8px}}
button{{font-size:1rem;padding:.5rem 1rem}} select{{font-size:1rem;padding:.4rem}}</style>
<h1>🌫️ FogShield Rider Alert</h1>
<p>Pre-ride fog warning for two-wheeler riders and pedestrians.
Pick a place; get a risk level, a safe-speed cap from braking physics,
and a spoken Hinglish warning.</p>
<form><select name=place>{places}</select> <select name=rider>{riders}</select>
<button>Check my ride</button>
<button name=demo value=1>RED demo scenario</button></form>
{alert_html}
<script>function speak(){{const t=document.getElementById('voice').textContent;
const u=new SpeechSynthesisUtterance(t);u.lang='hi-IN';u.rate=.92;
speechSynthesis.cancel();speechSynthesis.speak(u);}}</script>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        q = parse_qs(urlparse(self.path).query)
        body = page(q.get("place", ["Agra"])[0], q.get("rider", ["delivery rider"])[0],
                    demo="demo" in q).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print("FogShield at http://localhost:8766")
    HTTPServer(("127.0.0.1", 8766), Handler).serve_forever()
