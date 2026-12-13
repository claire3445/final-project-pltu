"""API TIRUAN untuk test. Angkanya karangan: JANGAN dipakai sebagai dataset atau hasil proyek."""

import calendar
import json
import threading
from functools import cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import numpy as np

KEY = "test-key"
FACILITY = 1
UNITS = ("1", "2")


@cache
def month_rows(year: int, month: int) -> tuple:
    rows = []
    for number, unit in enumerate(UNITS):
        rng = np.random.default_rng(year * 1000 + month * 10 + number)
        for day in range(1, calendar.monthrange(year, month)[1] + 1):
            for hour in range(24):
                load = float(np.clip(420 + 100 * np.sin(hour / 24 * 6.28) + rng.normal(0, 25),
                                     200, 560))
                op_time, flag = 1.0, "Measured"
                heat_rate = 9.2 + 0.9 * 500 / load + rng.normal(0, 0.12)
                if day == 5 and hour < 8:  # unit mati
                    op_time, load = 0.0, None
                elif day == 5 and hour < 12:  # start-up: beban rendah, boros
                    op_time, load = (0.5 if hour == 8 else 1.0), 90.0 + 20 * (hour - 8)
                    heat_rate = 16.0 + rng.normal(0, 1)
                elif rng.random() < 0.01:  # anomali yang ditanam
                    heat_rate += 1.8
                elif rng.random() < 0.02:
                    flag = "Substitute"
                heat = None if load is None else heat_rate * load * op_time
                rows.append({
                    "stateCode": "XX", "facilityName": "Pembangkit Tiruan",
                    "facilityId": FACILITY, "unitId": unit,
                    "date": f"{year}-{month:02d}-{day:02d}", "hour": hour,
                    "opTime": op_time, "grossLoad": None if load is None else round(load, 2),
                    "heatInput": None if heat is None else round(heat, 2),
                    "co2Mass": None if heat is None else round(heat * 0.103, 2),
                    "heatInputMeasureFlg": flag, "co2MassMeasureFlg": flag,
                    "primaryFuelInfo": "Coal", "unitType": "Dry bottom boiler",
                })
    if month == 3:  # sengaja ada data kotor supaya karantina teruji
        rows.append(dict(rows[0]))
        rows[1] = dict(rows[1], grossLoad=-5.0)
    return tuple(rows)


class Handler(BaseHTTPRequestHandler):
    fail_next = 0  # jumlah request berikutnya yang dijawab 503
    calls = 0

    def log_message(self, *args):
        pass

    def reply(self, status, body):
        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        Handler.calls += 1
        if self.headers.get("x-api-key") != KEY:
            return self.reply(403, {"error": "API_KEY_INVALID"})
        if Handler.fail_next > 0:
            Handler.fail_next -= 1
            return self.reply(503, {"error": "sementara"})
        url = urlparse(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        page, size = int(query["page"]), int(query["perPage"])
        if url.path.endswith("/apportioned/hourly"):
            year, month = map(int, query["beginDate"].split("-")[:2])
            rows = month_rows(year, month)
        elif url.path.endswith("/apportioned/monthly"):
            hourly = month_rows(int(query["year"]), int(query["month"]))
            rows = [{"unitId": u, "grossLoad": sum((r["grossLoad"] or 0) * r["opTime"]
                     for r in hourly if r["unitId"] == u)} for u in UNITS]
        elif url.path.endswith("/facilities/attributes"):
            rows = [{"stateCode": "XX", "facilityName": "Pembangkit Tiruan", "facilityId": FACILITY,
                     "unitId": u, "primaryFuelInfo": "Coal", "operatingStatus": "Operating",
                     "associatedGeneratorsAndNamePlateCapacity": f"G{u} (600)"} for u in UNITS]
        else:
            return self.reply(404, {"error": "tidak ada"})
        self.reply(200, {"items": list(rows[(page - 1) * size : page * size])})


def start(port: int = 0) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


if __name__ == "__main__":
    print("Mock API di http://127.0.0.1:8765 (key: test-key)")
    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
