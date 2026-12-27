"""NoorCharge - Cloud-Based Phone Charging Points Directory for Gaza.

Simple student prototype. Uses only the Python standard library so it is
easy to run locally and on a cloud container / app service.

REST API:
  GET    /api/points          list points (optional ?area=...&status=...)
  GET    /api/points/<id>     one point
  POST   /api/points          add a point        (admin only)
  PUT    /api/points/<id>     update a point     (admin only)
  DELETE /api/points/<id>     delete a point     (admin only)

Admin requests must send the header:  X-Admin-Password: <password>
The password comes from the ADMIN_PASSWORD environment variable.
"""
import json
import os
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

DB_PATH = os.environ.get("DB_PATH", "noorcharge.db")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "change-me")
PORT = int(os.environ.get("PORT", "8080"))

AREAS = ["Gaza City", "North Gaza", "Deir al-Balah", "Khan Younis", "Rafah"]
STATUSES = ["available", "crowded", "closed"]


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = db()
    conn.execute(
        """CREATE TABLE IF NOT EXISTS points (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            area TEXT NOT NULL,
            location TEXT NOT NULL,
            price TEXT NOT NULL,
            hours TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'available'
        )"""
    )
    count = conn.execute("SELECT COUNT(*) FROM points").fetchone()[0]
    if count == 0:
        # 50 sample records (sample data only, not real personal data)
        rows = []
        for i in range(1, 51):
            area = AREAS[(i - 1) % len(AREAS)]
            rows.append((
                f"Charging Point {i}",
                area,
                f"Sample location {i}, {area}",
                "Free" if i % 3 == 0 else "2 ILS / hour",
                "08:00 - 20:00",
                STATUSES[(i - 1) % len(STATUSES)],
            ))
        conn.executemany(
            "INSERT INTO points (name, area, location, price, hours, status)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            rows,
        )
    conn.commit()
    conn.close()


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NoorCharge</title>
<style>
body{font-family:Arial,sans-serif;margin:16px;background:#f7f7f7;color:#111}
h1{font-size:22px} .card{background:#fff;border-radius:10px;padding:12px;margin:10px 0}
.available{color:green}.crowded{color:#c77400}.closed{color:#b00020}
select,input,button{font-size:16px;padding:8px;margin:4px 0;width:100%;box-sizing:border-box}
</style></head><body>
<h1>NoorCharge</h1>
<p>Phone charging points in Gaza. Search by area:</p>
<select id="area" onchange="load()">
<option value="">All areas</option>
<option value="Gaza City">Gaza City</option><option value="North Gaza">North Gaza</option>
<option value="Deir al-Balah">Deir al-Balah</option><option value="Khan Younis">Khan Younis</option><option value="Rafah">Rafah</option>
</select>
<div id="list">Loading...</div>
<script>
async function load(){
  const area=document.getElementById('area').value;
  const url='/api/points'+(area?('?area='+encodeURIComponent(area)):'');
  const data=await (await fetch(url)).json();
  document.getElementById('list').innerHTML=data.map(p=>
    `<div class="card"><b>${p.name}</b> - ${p.area}<br>${p.location}<br>`+
    `Price: ${p.price} | Hours: ${p.hours}<br>`+
    `Status: <span class="${p.status}">${p.status}</span></div>`).join('')
    || '<p>No points found.</p>';
}
load();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def send_json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def is_admin(self):
        return self.headers.get("X-Admin-Password") == ADMIN_PASSWORD

    def read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        return json.loads(self.rfile.read(length) or b"{}")

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            body = PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if parsed.path == "/api/points":
            q = parse_qs(parsed.query)
            sql = "SELECT * FROM points WHERE 1=1"
            args = []
            if q.get("area"):
                sql += " AND area = ?"; args.append(q["area"][0])
            if q.get("status"):
                sql += " AND status = ?"; args.append(q["status"][0])
            conn = db()
            rows = [dict(r) for r in conn.execute(sql, args)]
            conn.close()
            self.send_json(200, rows)
            return
        if parsed.path.startswith("/api/points/"):
            pid = parsed.path.rsplit("/", 1)[-1]
            conn = db()
            row = conn.execute("SELECT * FROM points WHERE id = ?", (pid,)).fetchone()
            conn.close()
            if row is None:
                self.send_json(404, {"error": "not found"})
            else:
                self.send_json(200, dict(row))
            return
        self.send_json(404, {"error": "not found"})

    def do_POST(self):
        if urlparse(self.path).path != "/api/points":
            return self.send_json(404, {"error": "not found"})
        if not self.is_admin():
            return self.send_json(401, {"error": "admin only"})
        d = self.read_json()
        conn = db()
        cur = conn.execute(
            "INSERT INTO points (name, area, location, price, hours, status)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (d["name"], d["area"], d["location"], d["price"], d["hours"],
             d.get("status", "available")),
        )
        conn.commit()
        new_id = cur.lastrowid
        conn.close()
        self.send_json(201, {"id": new_id})

    def do_PUT(self):
        parsed = urlparse(self.path)
        if not parsed.path.startswith("/api/points/"):
            return self.send_json(404, {"error": "not found"})
        if not self.is_admin():
            return self.send_json(401, {"error": "admin only"})
        pid = parsed.path.rsplit("/", 1)[-1]
        d = self.read_json()
        conn = db()
        conn.execute(
            "UPDATE points SET name=?, area=?, location=?, price=?, hours=?,"
            " status=? WHERE id=?",
            (d["name"], d["area"], d["location"], d["price"], d["hours"],
             d.get("status", "available"), pid),
        )
        conn.commit()
        conn.close()
        self.send_json(200, {"updated": int(pid)})

    def do_DELETE(self):
        parsed = urlparse(self.path)
        if not parsed.path.startswith("/api/points/"):
            return self.send_json(404, {"error": "not found"})
        if not self.is_admin():
            return self.send_json(401, {"error": "admin only"})
        pid = parsed.path.rsplit("/", 1)[-1]
        conn = db()
        conn.execute("DELETE FROM points WHERE id = ?", (pid,))
        conn.commit()
        conn.close()
        self.send_json(200, {"deleted": int(pid)})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    init_db()
    print(f"NoorCharge running on port {PORT}")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
