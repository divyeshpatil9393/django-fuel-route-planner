"""Project city-centre stations onto a route, then choose cheaper fuel."""
import math
from collections import defaultdict
from fuel.data import stations

MPG = 10
RANGE = 500
TANK = RANGE / MPG
CORRIDOR_MILES = 5
CELL = .25

def miles(a, b):
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    h = math.sin((lat2-lat1)/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2
    return 3958.76 * 2 * math.asin(min(1, math.sqrt(h)))

def project(point, start, end):
    """Return fraction along a segment and approximate perpendicular miles."""
    scale = 69 * math.cos(math.radians((start[0]+end[0])/2))
    x, y = (end[1]-start[1])*scale, (end[0]-start[0])*69
    px, py = (point[1]-start[1])*scale, (point[0]-start[0])*69
    length_sq = x*x + y*y
    t = max(0, min(1, (px*x+py*y)/length_sq)) if length_sq else 0
    return t, math.hypot(px-t*x, py-t*y)

def corridor_stations(geometry, route_miles, fuel_stations):
    # Grid limits candidate checks to the nearby cities, rather than all stations.
    points = [(lat, lon) for lon, lat in geometry["coordinates"]]
    if len(points) < 2:
        return []
    grid = defaultdict(list)
    for station in fuel_stations:
        grid[(math.floor(station["latitude"]/CELL), math.floor(station["longitude"]/CELL))].append(station)
    lengths = [miles(a,b) for a,b in zip(points, points[1:])]
    factor = route_miles / sum(lengths) if sum(lengths) else 0
    best = {}
    cumulative = 0
    for a,b,length in zip(points, points[1:], lengths):
        lat_pad = CORRIDOR_MILES / 69
        lon_pad = lat_pad / max(.1, math.cos(math.radians(max(abs(a[0]),abs(b[0])))))
        for i in range(math.floor((min(a[0],b[0])-lat_pad)/CELL), math.floor((max(a[0],b[0])+lat_pad)/CELL)+1):
            for j in range(math.floor((min(a[1],b[1])-lon_pad)/CELL), math.floor((max(a[1],b[1])+lon_pad)/CELL)+1):
                for station in grid.get((i,j),[]):
                    fraction, offset = project((station["latitude"],station["longitude"]),a,b)
                    if offset <= CORRIDOR_MILES and (station["id"] not in best or offset < best[station["id"]]["offset"]):
                        best[station["id"]] = {**station,"mile":(cumulative+fraction*length)*factor,"offset":offset}
        cumulative += length
    # Same city centroid: cheapest listed truckstop is the candidate.
    unique = {}
    for station in best.values():
        position = (station["latitude"],station["longitude"])
        if position not in unique or station["price_per_gallon"] < unique[position]["price_per_gallon"]:
            unique[position] = station
    return sorted(unique.values(), key=lambda item: item["mile"])

def optimize(route_miles, candidates, origin_price, origin_label):
    """Fixed-route greedy fueling: buy enough to reach first cheaper station;
    if no cheaper station is reachable, fill up only as far as needed.
    Starting tank is modeled empty, with initial fuel valued at a nearby price."""
    if route_miles <= 1e-8:
        return [], 0.0
    start = {"name": origin_label, "mile": 0.0, "price_per_gallon": origin_price,
             "origin_estimate": True}
    end = {"name": "Destination", "mile": route_miles, "price_per_gallon": 0.0}
    options = [start] + [s for s in candidates if 0.01<s["mile"]<route_miles-0.01] + [end]
    stops, fuel, total, index = [], 0.0, 0.0, 0
    while index < len(options)-1:
        current = options[index]
        reachable = [j for j in range(index+1,len(options))
                     if options[j]["mile"]-current["mile"]<=RANGE+1e-8]
        if not reachable:
            raise ValueError(f"No listed fuel stop within {RANGE} route miles after mile {current['mile']:.0f}.")
        cheaper = next((j for j in reachable if options[j]["price_per_gallon"] < current["price_per_gallon"]), None)
        if cheaper is not None:
            next_index = cheaper
            target = (options[next_index]["mile"]-current["mile"])/MPG
        else:
            next_index = min(reachable, key=lambda j:(options[j]["price_per_gallon"], -options[j]["mile"]))
            target = min(TANK, (route_miles-current["mile"])/MPG)
        purchase = max(0.0,target-fuel)
        cost = purchase*current["price_per_gallon"]
        if purchase>1e-8:
            stops.append({**{k:v for k,v in current.items() if k not in ("mile","offset")},
                          "route_mile":round(current["mile"],2),
                          "gallons":round(purchase,3),"cost_usd":round(cost,2),
                          **({"distance_from_route_miles":round(current["offset"],2)} if "offset" in current else {})})
        total += cost
        fuel += purchase-(options[next_index]["mile"]-current["mile"])/MPG
        index = next_index
    return stops, round(total,2)

def fuel_plan(start, route):
    all_stations = stations()
    if not all_stations:
        raise ValueError("No matching fuel price records were available.")
    ranked = [(miles(start,(s["latitude"],s["longitude"])),s) for s in all_stations]
    close = [(distance,s) for distance,s in ranked if distance <= 10]
    distance,nearby = min(close,key=lambda pair:(pair[1]["price_per_gallon"],pair[0])) if close else min(ranked,key=lambda pair:pair[0])
    route_miles = route["distance_miles"]
    candidates = [s for s in corridor_stations(route["geometry"],route_miles,all_stations)
                  if s["mile"] >= 15]
    stops, cost = optimize(route_miles,candidates,nearby["price_per_gallon"],
                           f"Starting fuel estimate (reference: {nearby['name']})")
    return {"distance_miles":round(route_miles,2), "duration_hours":round(route["duration_hours"],2),
            "fuel_efficiency_mpg":MPG,"max_range_miles":RANGE,
            "gallons_required":round(route_miles/MPG,3),"total_fuel_cost_usd":cost,
            "fuel_stops":stops,"candidate_stations":len(candidates),
            "origin_price_reference_distance_miles":round(distance,2),
            "assumptions":["City-centre coordinates approximate truckstop location; pins are not exact addresses.",
                           "Fuel costs use CSV median price per station; real-time prices may differ.",
                           "Starting fuel is valued at the cheapest listed price within 10 miles of the departure city centre (or nearest if none).",
                           "On-route mileage only; detours to stations are not included. Verify real station locations before travel."]}
