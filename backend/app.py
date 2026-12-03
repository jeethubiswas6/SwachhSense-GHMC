"""
Smart Waste Management Backend
- Serves frontend dashboard (static)
- REST APIs for bins, ingest, alerts, route optimization
- Simulates 8 Hyderabad bins if no hardware connected
- MQTT subscriber optional (disable if no broker)
Run: python app.py -> http://localhost:5000
"""
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import sqlite3, os, json, time, random, threading
from datetime import datetime, timedelta
import math
import numpy as np

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, "waste.db")
FRONTEND_DIR = os.path.join(os.path.dirname(APP_DIR), "frontend")

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")
CORS(app)

# --- Config: Hyderabad bins (real GHMC wards) ---
SEED_BINS = [
    {"id":"BIN_HYD_001","name":"Banjara Hills Rd No.12","lat":17.4239,"lon":78.45,"ward":"Banjara Hills","area":"Road No 12, Near GVK One"},
    {"id":"BIN_HYD_002","name":"Jubilee Hills Checkpost","lat":17.4326,"lon":78.407,"ward":"Jubilee Hills","area":"Checkpost Junction"},
    {"id":"BIN_HYD_003","name":"HITECH City MMTS","lat":17.4435,"lon":78.3772,"ward":"Serilingampally","area":"MMTS Station, HITECH"},
    {"id":"BIN_HYD_004","name":"Gachibowli Stadium","lat":17.4401,"lon":78.3489,"ward":"Gachibowli","area":"Stadium Main Gate"},
    {"id":"BIN_HYD_005","name":"Charminar Bus Stop","lat":17.3616,"lon":78.4747,"ward":"Old City","area":"Charminar, Laad Bazaar"},
    {"id":"BIN_HYD_006","name":"Secunderabad Station","lat":17.4399,"lon":78.4983,"ward":"Secunderabad","area":"Station Road, Platform 1"},
    {"id":"BIN_HYD_007","name":"KBR Park Entrance","lat":17.4206,"lon":78.4142,"ward":"Banjara Hills","area":"KBR Park Gate"},
    {"id":"BIN_HYD_008","name":"LB Nagar Metro","lat":17.3457,"lon":78.5522,"ward":"LB Nagar","area":"Metro Station, NH65"},
]

DEPOT = {"lat":17.3850, "lon":78.4867, "name":"GHMC Depot - Tank Bund"} # truck start

def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS bins(
        id TEXT PRIMARY KEY, name TEXT, lat REAL, lon REAL, ward TEXT, area TEXT, bin_height_cm REAL DEFAULT 90, installed_at TEXT)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS readings(
        id INTEGER PRIMARY KEY AUTOINCREMENT, bin_id TEXT, fill_pct REAL, weight_kg REAL, temp_c REAL, humidity REAL, battery_v REAL, lat REAL, lon REAL, ts TEXT)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS alerts(
        id INTEGER PRIMARY KEY AUTOINCREMENT, bin_id TEXT, type TEXT, severity TEXT, fill_pct REAL, message TEXT, created_at TEXT, resolved INTEGER DEFAULT 0)""")
    # seed bins
    for b in SEED_BINS:
        cur.execute("INSERT OR IGNORE INTO bins(id,name,lat,lon,ward,area) VALUES(?,?,?,?,?,?)",
                    (b["id"], b["name"], b["lat"], b["lon"], b["ward"], b["area"]))
    conn.commit()
    # seed some history if empty
    cur.execute("SELECT COUNT(*) as c FROM readings")
    if cur.fetchone()["c"] < 20:
        print("Seeding historical readings...")
        now = datetime.now()
        for b in SEED_BINS:
            base = random.uniform(15, 55)
            for i in range(36): # last 36 readings ~ 9 hours every 15 min
                ts = now - timedelta(minutes=15*(36-i))
                # add trend + noise
                trend = i * random.uniform(0.6, 1.4) # bins fill over time
                noise = random.uniform(-4, 4)
                fill = min(98, max(5, base + trend + noise))
                # simulate collection reset if hits 92
                if fill > 92 and i>10:
                    fill = random.uniform(8, 18)
                    base = fill
                weight = fill * 0.45 + random.uniform(-1,2) # ~0.45kg per %
                cur.execute("INSERT INTO readings(bin_id,fill_pct,weight_kg,temp_c,humidity,battery_v,lat,lon,ts) VALUES(?,?,?,?,?,?,?,?,?)",
                            (b["id"], round(fill,1), round(weight,1), round(random.uniform(29,36),1), round(random.uniform(45,68),1), round(random.uniform(3.7,4.15),2), b["lat"], b["lon"], ts.isoformat()))
        conn.commit()
        print("Seeded.")
    conn.close()

init_db()

# --- Helpers ---
def haversine(lat1, lon1, lat2, lon2):
    R=6371
    dlat=math.radians(lat2-lat1); dlon=math.radians(lon2-lon1)
    a= math.sin(dlat/2)**2 + math.cos(math.radians(lat1))*math.cos(math.radians(lat2))*math.sin(dlon/2)**2
    return 2*R*math.asin(math.sqrt(a))

def get_latest_per_bin():
    conn=get_db()
    cur=conn.cursor()
    cur.execute("""
        SELECT r.* FROM readings r
        INNER JOIN (SELECT bin_id, MAX(ts) as max_ts FROM readings GROUP BY bin_id) m
        ON r.bin_id=m.bin_id AND r.ts=m.max_ts
    """)
    rows=cur.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def predict_hours_to_full(bin_id):
    """Simple linear regression on last 24h"""
    conn=get_db(); cur=conn.cursor()
    cur.execute("SELECT fill_pct, ts FROM readings WHERE bin_id=? ORDER BY ts DESC LIMIT 96", (bin_id,))
    rows=cur.fetchall(); conn.close()
    if len(rows)<6:
        return None
    # reverse chronological to time order
    rows=list(reversed(rows))
    y=np.array([r["fill_pct"] for r in rows])
    # x as hours since start
    x=np.arange(len(rows))*0.25 # 15 min =0.25h
    # linear regression via polyfit
    try:
        slope, intercept = np.polyfit(x, y, 1)
        if slope <=0.05: # not filling
            return None
        current=y[-1]
        if current>=100: return 0
        hours=(100-current)/slope
        return round(float(hours),1)
    except:
        return None

def compute_route(bin_ids=None):
    """Nearest neighbor + 2-opt using haversine"""
    conn=get_db(); cur=conn.cursor()
    if bin_ids:
        placeholders=",".join(["?"]*len(bin_ids))
        cur.execute(f"SELECT * FROM bins WHERE id IN ({placeholders})", bin_ids)
    else:
        # default: bins needing collection (>60%)
        latest=get_latest_per_bin()
        need=[r["bin_id"] for r in latest if r["fill_pct"]>=60]
        if not need:
            # if none need, return empty
            conn.close()
            return {"distance_km":0,"path":[],"optimized":True}
        cur.execute(f"SELECT * FROM bins WHERE id IN ({','.join(['?']*len(need))})", need)
    bins=[dict(r) for r in cur.fetchall()]
    conn.close()
    if not bins:
        return {"distance_km":0,"path":[]}
    # nearest neighbor starting at depot
    unvisited=bins.copy()
    path=[]
    cur_lat, cur_lon = DEPOT["lat"], DEPOT["lon"]
    total=0
    path.append({"id":"DEPOT","name":DEPOT["name"],"lat":cur_lat,"lon":cur_lon, "type":"depot"})
    while unvisited:
        # find nearest
        nearest=min(unvisited, key=lambda b: haversine(cur_lat,cur_lon,b["lat"],b["lon"]))
        d=haversine(cur_lat,cur_lon,nearest["lat"],nearest["lon"])
        total+=d
        path.append({"id":nearest["id"],"name":nearest["name"],"lat":nearest["lat"],"lon":nearest["lon"],"ward":nearest["ward"]})
        cur_lat,cur_lon=nearest["lat"],nearest["lon"]
        unvisited.remove(nearest)
    # 2-opt improvement (simple swap)
    improved=True
    iter_count=0
    while improved and iter_count<5:
        improved=False
        for i in range(1,len(path)-2):
            for j in range(i+1,len(path)-1):
                # calculate gain swapping i-j
                a=path[i-1]; b=path[i]; c=path[j]; d2=path[j+1] if j+1<len(path) else None
                if d2 is None: continue
                old = haversine(a["lat"],a["lon"],b["lat"],b["lon"]) + haversine(c["lat"],c["lon"],d2["lat"],d2["lon"])
                new = haversine(a["lat"],a["lon"],c["lat"],c["lon"]) + haversine(b["lat"],b["lon"],d2["lat"],d2["lon"])
                if new < old -0.01:
                    path[i:j+1]=reversed(path[i:j+1])
                    total = total - old + new
                    improved=True
        iter_count+=1
    # recalc total accurately
    total_recalc=sum(haversine(path[k]["lat"],path[k]["lon"],path[k+1]["lat"],path[k+1]["lon"]) for k in range(len(path)-1))
    return {"distance_km": round(total_recalc,2), "path":path, "optimized":True}

# --- Simulation thread: bins evolve in real time ---
SIMULATING=True
def simulator():
    while SIMULATING:
        time.sleep(12) # update every 12 sec for lively demo
        conn=get_db(); cur=conn.cursor()
        latest=get_latest_per_bin()
        for r in latest:
            # evolve fill: +0.3 to +1.2 per cycle (simulates real fill)
            delta = random.uniform(0.2, 1.0)
            # random dump event (someone throws large trash)
            if random.random()<0.04:
                delta+= random.uniform(8,14)
            new_fill = min(99, r["fill_pct"]+delta)
            # if collected recently? 2% chance of manual collection reset
            if random.random()<0.015:
                new_fill = random.uniform(5,12)
                # log collection
                cur.execute("INSERT INTO alerts(bin_id,type,severity,fill_pct,message,created_at) VALUES(?,?,?,?,?,?)",
                            (r["bin_id"],"COLLECTED","info",new_fill,"Bin collected by truck - auto reset", datetime.now().isoformat()))
            new_weight = new_fill*0.42 + random.uniform(-0.8,0.8)
            # battery slow drain
            new_batt = max(3.55, r["battery_v"] - random.uniform(0,0.003))
            # insert
            # get bin coords
            cur.execute("SELECT lat,lon FROM bins WHERE id=?",(r["bin_id"],))
            b=cur.fetchone()
            cur.execute("INSERT INTO readings(bin_id,fill_pct,weight_kg,temp_c,humidity,battery_v,lat,lon,ts) VALUES(?,?,?,?,?,?,?,?,?)",
                        (r["bin_id"], round(new_fill,1), round(new_weight,1), round(random.uniform(28,37),1), round(random.uniform(42,70),1), round(new_batt,2), b["lat"], b["lon"], datetime.now().isoformat()))
            # alerts
            if new_fill>=90:
                cur.execute("INSERT INTO alerts(bin_id,type,severity,fill_pct,message,created_at) VALUES(?,?,?,?,?,?)",
                            (r["bin_id"],"CRITICAL","critical",new_fill,f"CRITICAL: {r['bin_id']} at {new_fill}% - Overflow imminent!", datetime.now().isoformat()))
            elif new_fill>=70 and random.random()<0.3: # throttle warnings
                cur.execute("INSERT INTO alerts(bin_id,type,severity,fill_pct,message,created_at) VALUES(?,?,?,?,?,?)",
                            (r["bin_id"],"WARNING","warning",new_fill,f"Warning: {r['bin_id']} at {new_fill}% - Schedule pickup", datetime.now().isoformat()))
        conn.commit(); conn.close()

threading.Thread(target=simulator, daemon=True).start()

# --- Routes ---
@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")

@app.route("/api/bins")
def api_bins():
    conn=get_db(); cur=conn.cursor()
    cur.execute("SELECT * FROM bins")
    bins=[dict(row) for row in cur.fetchall()]
    latest=get_latest_per_bin()
    latest_map={r["bin_id"]:r for r in latest}
    result=[]
    for b in bins:
        r=latest_map.get(b["id"])
        if r:
            hours=predict_hours_to_full(b["id"])
            status="normal"
            if r["fill_pct"]>=90: status="critical"
            elif r["fill_pct"]>=70: status="warning"
            elif r["fill_pct"]>=60: status="attention"
            # offline check: last reading >40 min old
            try:
                last_ts=datetime.fromisoformat(r["ts"])
                offline = (datetime.now()-last_ts).total_seconds()>2400
            except: offline=False
            if offline: status="offline"
            result.append({
                "id":b["id"],"name":b["name"],"lat":b["lat"],"lon":b["lon"],"ward":b["ward"],"area":b["area"],
                "fill_pct":r["fill_pct"],"weight_kg":r["weight_kg"],"temp_c":r["temp_c"],"battery_v":r["battery_v"],"last_update":r["ts"],
                "status":status, "hours_to_full": hours
            })
        else:
            result.append({**b, "fill_pct":0,"status":"offline","hours_to_full":None})
    conn.close()
    return jsonify(result)

@app.route("/api/bins/<bin_id>/history")
def api_history(bin_id):
    limit=request.args.get("limit", default=48, type=int)
    conn=get_db(); cur=conn.cursor()
    cur.execute("SELECT * FROM readings WHERE bin_id=? ORDER BY ts DESC LIMIT ?", (bin_id, limit))
    rows=[dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify(list(reversed(rows)))

@app.route("/api/alerts")
def api_alerts():
    conn=get_db(); cur=conn.cursor()
    cur.execute("SELECT * FROM alerts ORDER BY created_at DESC LIMIT 30")
    rows=[dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify(rows)

@app.route("/api/stats")
def api_stats():
    latest=get_latest_per_bin()
    total=len(latest)
    critical=len([r for r in latest if r["fill_pct"]>=90])
    warning=len([r for r in latest if 70<=r["fill_pct"]<90])
    avg_fill= round(sum(r["fill_pct"] for r in latest)/total,1) if total else 0
    total_waste = round(sum(r["weight_kg"] for r in latest),1)
    conn=get_db(); cur=conn.cursor()
    cur.execute("SELECT COUNT(*) as c FROM alerts WHERE created_at > datetime('now','-24 hours')")
    alerts24=cur.fetchone()["c"]
    conn.close()
    # fuel saved calc: unoptimized vs optimized
    all_ids=[r["bin_id"] for r in latest]
    unopt_distance = sum(haversine(SEED_BINS[i]["lat"],SEED_BINS[i]["lon"], SEED_BINS[i+1]["lat"],SEED_BINS[i+1]["lon"]) for i in range(len(SEED_BINS)-1)) + haversine(DEPOT["lat"],DEPOT["lon"], SEED_BINS[0]["lat"],SEED_BINS[0]["lon"])
    opt=compute_route()
    fuel_saved = round(max(0, unopt_distance - opt["distance_km"])*0.28,2) # 0.28L per km truck
    return jsonify({
        "total_bins":total, "critical":critical, "warning":warning, "avg_fill":avg_fill,
        "total_waste_kg":total_waste, "alerts_24h":alerts24,
        "optimized_distance_km":opt["distance_km"], "unoptimized_distance_km":round(unopt_distance,2),
        "fuel_saved_litres": fuel_saved, "co2_saved_kg": round(fuel_saved*2.31,2)
    })

@app.route("/api/optimize-route", methods=["GET","POST"])
def api_optimize():
    data=request.get_json(silent=True) or {}
    bin_ids=data.get("bin_ids") # optional filter
    # GET via query param ?bins=BIN_HYD_001,BIN_HYD_002
    if not bin_ids:
        q=request.args.get("bins")
        if q: bin_ids=[s.strip() for s in q.split(",") if s.strip()]
    result=compute_route(bin_ids)
    return jsonify(result)

@app.route("/api/ingest", methods=["POST"])
def api_ingest():
    data=request.get_json(force=True)
    # auth token simple check
    # if data.get("token")!="bin_secret_001": return jsonify({"error":"unauthorized"}),401
    bin_id=data.get("bin_id") or data.get("device_id")
    if not bin_id: return jsonify({"error":"bin_id required"}),400
    conn=get_db(); cur=conn.cursor()
    cur.execute("SELECT * FROM bins WHERE id=?", (bin_id,))
    bin_row=cur.fetchone()
    if not bin_row:
        # auto-register unknown bin
        cur.execute("INSERT INTO bins(id,name,lat,lon,ward,area) VALUES(?,?,?,?,?,?)",
                    (bin_id, bin_id, data.get("lat",17.385), data.get("lon",78.4867), "Unknown","Auto"))
    cur.execute("INSERT INTO readings(bin_id,fill_pct,weight_kg,temp_c,humidity,battery_v,lat,lon,ts) VALUES(?,?,?,?,?,?,?,?,?)",
                (bin_id, data.get("fill_pct", data.get("fill",0)), data.get("weight_kg",0), data.get("temp_c",0), data.get("humidity",0), data.get("battery_v",0), data.get("lat"), data.get("lon"), datetime.now().isoformat()))
    # alert logic
    fill=data.get("fill_pct",0)
    if fill>=90:
        cur.execute("INSERT INTO alerts(bin_id,type,severity,fill_pct,message,created_at) VALUES(?,?,?,?,?,?)",
                    (bin_id,"CRITICAL","critical",fill,f"CRITICAL: {bin_id} {fill}%", datetime.now().isoformat()))
    conn.commit(); conn.close()
    return jsonify({"status":"ok", "bin_id":bin_id})

@app.route("/api/collect/<bin_id>", methods=["POST"])
def api_collect(bin_id):
    conn=get_db(); cur=conn.cursor()
    cur.execute("SELECT * FROM bins WHERE id=?",(bin_id,))
    if not cur.fetchone(): return jsonify({"error":"not found"}),404
    # insert reset reading 5%
    cur.execute("SELECT lat,lon FROM bins WHERE id=?",(bin_id,))
    b=cur.fetchone()
    cur.execute("INSERT INTO readings(bin_id,fill_pct,weight_kg,temp_c,humidity,battery_v,lat,lon,ts) VALUES(?,?,?,?,?,?,?,?,?)",
                (bin_id, random.uniform(4,9), random.uniform(1,3), 31, 55, 4.1, b["lat"], b["lon"], datetime.now().isoformat()))
    cur.execute("INSERT INTO alerts(bin_id,type,severity,fill_pct,message,created_at) VALUES(?,?,?,?,?,?)",
                (bin_id,"COLLECTED","info",0,f"Collected {bin_id} - bin emptied", datetime.now().isoformat()))
    conn.commit(); conn.close()
    return jsonify({"status":"collected"})

@app.route("/api/report/daily")
def api_report():
    date=request.args.get("date", datetime.now().date().isoformat())
    conn=get_db(); cur=conn.cursor()
    cur.execute("SELECT bin_id, AVG(fill_pct) as avg_fill, MAX(fill_pct) as max_fill, COUNT(*) as readings FROM readings WHERE date(ts)=date(?) GROUP BY bin_id", (date,))
    rows=[dict(r) for r in cur.fetchall()]
    conn.close()
    return jsonify({"date":date, "ward":"All Wards - GHMC", "summary":rows, "generated_at": datetime.now().isoformat()})

if __name__=="__main__":
    print("*\n* Smart Waste Backend running")
    print("* Dashboard: http://localhost:5000")
    print("* API: http://localhost:5000/api/bins")
    print("* Ingest: POST http://localhost:5000/api/ingest {bin_id, fill_pct}\n*")
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
