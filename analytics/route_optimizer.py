"""
Route Optimizer for Smart Waste Management
- Haversine distance
- Nearest Neighbor + 2-opt
- Production upgrade hint: OR-Tools VRP
"""
import math, itertools, random

def haversine(lat1, lon1, lat2, lon2):
    R=6371
    dlat=math.radians(lat2-lat1); dlon=math.radians(lon2-lon1)
    a=math.sin(dlat/2)**2 + math.cos(math.radians(lat1))*math.cos(math.radians(lat2))*math.sin(dlon/2)**2
    return 2*R*math.asin(math.sqrt(a))

def nearest_neighbor(depot, bins):
    """Returns path (list of bins in order) and distance"""
    unvisited=bins.copy()
    cur=depot
    path=[]
    total=0
    while unvisited:
        nxt=min(unvisited, key=lambda b: haversine(cur["lat"],cur["lon"], b["lat"],b["lon"]))
        total+=haversine(cur["lat"],cur["lon"], nxt["lat"],nxt["lon"])
        path.append(nxt)
        cur=nxt
        unvisited.remove(nxt)
    return path, total

def two_opt(path, depot):
    """2-opt improvement"""
    # include depot as start for distance calc
    def total_dist(p):
        d=haversine(depot["lat"],depot["lon"], p[0]["lat"],p[0]["lon"]) if p else 0
        for i in range(len(p)-1):
            d+=haversine(p[i]["lat"],p[i]["lon"], p[i+1]["lat"],p[i+1]["lon"])
        return d
    best=path
    best_dist=total_dist(best)
    improved=True
    while improved:
        improved=False
        for i in range(len(best)-1):
            for j in range(i+1, len(best)):
                if j-i==1: continue
                new_path=best[:i] + list(reversed(best[i:j+1])) + best[j+1:]
                new_dist=total_dist(new_path)
                if new_dist < best_dist - 1e-6:
                    best=new_path; best_dist=new_dist; improved=True
        # loop again if improved
    return best, best_dist

def optimize(depot, bins):
    if not bins: return [], 0
    nn_path, nn_dist = nearest_neighbor(depot, bins)
    opt_path, opt_dist = two_opt(nn_path, depot)
    return opt_path, opt_dist

# --- Demo with Hyderabad bins ---
if __name__=="__main__":
    depot={"lat":17.3850,"lon":78.4867,"name":"GHMC Depot"}
    bins=[
        {"id":"BIN_HYD_001","name":"Banjara Hills Rd No.12","lat":17.4239,"lon":78.45},
        {"id":"BIN_HYD_002","name":"Jubilee Hills Checkpost","lat":17.4326,"lon":78.407},
        {"id":"BIN_HYD_003","name":"HITECH City MMTS","lat":17.4435,"lon":78.3772},
        {"id":"BIN_HYD_004","name":"Gachibowli Stadium","lat":17.4401,"lon":78.3489},
        {"id":"BIN_HYD_005","name":"Charminar Bus Stop","lat":17.3616,"lon":78.4747},
        {"id":"BIN_HYD_006","name":"Secunderabad Station","lat":17.4399,"lon":78.4983},
    ]
    # unoptimized distance (naive order as listed)
    unopt=sum(haversine(bins[i]["lat"],bins[i]["lon"], bins[i+1]["lat"],bins[i+1]["lon"]) for i in range(len(bins)-1))
    unopt+=haversine(depot["lat"],depot["lon"], bins[0]["lat"],bins[0]["lon"])
    path, dist = optimize(depot, bins)
    print(f"Unoptimized: {unopt:.2f} km")
    print(f"Optimized  : {dist:.2f} km")
    print(f"Saved      : {unopt-dist:.2f} km ({((unopt-dist)/unopt*100):.1f}%)")
    print("Route:")
    print(" -> ".join([depot["name"]] + [b["name"] for b in path]))
    # Fuel calc: 3.5 km per litre for truck (approx)
    print(f"Fuel saved: {(unopt-dist)*0.28:.2f} L per trip (~Rs {(unopt-dist)*0.28*102:.0f})")

