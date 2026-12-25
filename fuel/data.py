"""Read the original fuel prices once, and resolve city/state offline."""
import csv
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from statistics import median
import re
import os
import hashlib
import gzip

DATA = Path(__file__).resolve().parents[1] / "data"

def key(city):
    return re.sub(r"[^a-z0-9]+", "", city.casefold())

@lru_cache(maxsize=1)
def cities():
    plain = DATA / "us-cities.csv"
    stream = plain.open(encoding="utf-8") if plain.exists() else gzip.open(DATA / "us-cities.csv.gz", "rt", encoding="utf-8")
    with stream as file:
        return {(key(row["city"]), row["state"]): (float(row["latitude"]), float(row["longitude"]))
                for row in csv.DictReader(file)}

def resolve(value):
    if not isinstance(value, str) or "," not in value:
        raise ValueError("Use 'City, ST', for example Chicago, IL.")
    city, state = value.rsplit(",", 1)
    result = cities().get((key(city.strip()), state.strip().upper()))
    if result is None:
        raise ValueError(f"USA city/state not found: {value}. Use the 2-letter state abbreviation.")
    return result

def supplied_path():
    return Path(os.environ.get("FUEL_PRICE_CSV", str(DATA / "fuel-prices.csv")))

def source_label():
    return "supplied_csv" if supplied_path().is_file() else "synthetic_demo"

@lru_cache(maxsize=1)
def stations():
    """Repeated price observations for a truckstop use their median."""
    if source_label() == "synthetic_demo":
        result = []
        for (city, state), (lat, lon) in cities().items():
            digest = hashlib.sha256(f"{city},{state}".encode()).digest()
            price = 2.75 + int.from_bytes(digest[:2], "big") % 151 / 100
            result.append({"id": f"demo-{city}-{state}", "name": f"Fictional demo stop: {city.title()}, {state}", "address": "", "city": city, "state": state, "latitude": lat, "longitude": lon, "price_per_gallon": price})
        return result
    grouped = defaultdict(list)
    details = {}
    with supplied_path().open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            try:
                point = cities()[(key(row["City"].strip()), row["State"].strip().upper())]
                price = float(row["Retail Price"])
                if not 0 < price < 20:
                    continue
            except (KeyError, ValueError, TypeError):
                continue
            station_id = row["OPIS Truckstop ID"]
            grouped[station_id].append(price)
            details[station_id] = {"id": station_id, "name": row["Truckstop Name"].strip(),
                "address": row["Address"].strip(), "city": row["City"].strip(),
                "state": row["State"].strip(), "latitude": point[0], "longitude": point[1]}
    return [{**details[i], "price_per_gallon": round(median(prices), 4)}
            for i, prices in grouped.items()]
