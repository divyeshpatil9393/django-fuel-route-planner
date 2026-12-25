# Fuel Route Planner — Django reference project

A small, explainable Django API for a USA road route, estimated fuel stops and fuel cost. This is a **reference implementation** to run, review, understand and adapt before presenting it as part of your assessment. Credit AI assistance honestly if asked, and follow the employer's assessment instructions.

## Live demo

[Open the deployed Fuel Route Planner](https://django-fuel-route-planner.onrender.com/)

The public demo uses clearly labeled synthetic fuel prices and stops. The original assessment CSV is not published; use it privately for assessment results. The free Render service may take a moment to wake up.

## 1. Run in VS Code (Windows)

Extract the ZIP. Open the extracted folder in VS Code and open Terminal.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test fuel
.\.venv\Scripts\python.exe manage.py runserver
```

Work directly with the venv Python; no PowerShell activation required. Python 3.12 or later is appropriate for Django 6.1.4. On macOS/Linux use `python3 -m venv .venv` and `.venv/bin/python` instead.

Open http://127.0.0.1:8000/ for a map preview. Internet access is required for OSRM routing and the Leaflet/OpenStreetMap map, but the CSV calculations run locally.

## 2. Demonstrate the API using Postman

* Method: POST
* URL: http://127.0.0.1:8000/api/route/
* Body → raw → JSON:

```json
{"start": "Chicago, IL", "finish": "New York, NY"}
```

Click Send. Expect HTTP 200 with distance_miles, duration_hours, gallons_required, total_fuel_cost_usd, fuel_stops (including price and gallons purchased), route_geojson and assumptions. Do not promise a fixed result: the public routing service's road data may change.

Also try an invalid city, such as Paris, FR, and show the descriptive 400 error. The health endpoint is GET /api/health/.

## 3. What happens internally

```text
Request → views.py → data.py (resolve City, ST offline)
                    → routing.py (one OSRM request, cached)
                    → planner.py (route corridor + cheaper fuel)
                    → JSON and map preview
```

* **data.py:** Reads the supplied fuel CSV and the GeoNames US postal-place coordinate table. Repeated observations per truckstop use the median price. It caches the lookup data.
* **routing.py:** Gets road distance and GeoJSON line geometry from the public OSRM demonstration service, one request per new city pair. Repeated routes can be cached. A production service should use its own routing instance or an appropriately provisioned provider.
* **planner.py:** Uses a spatial grid to examine nearby station cities and projects them onto the route. Keeps candidate city centres within five miles and ignores candidate stops in the first 15 miles, to avoid immediate tiny refueling stops.
* **Greedy fueling:** The vehicle has a maximum of 500 miles at 10 MPG, so capacity is 50 gallons. When a cheaper reachable station exists, buy enough to reach it; otherwise fill up only as far as necessary. The destination is modeled as a zero-price endpoint, so no extra fuel is purchased after arrival. If no reachable station exists, return a clear error instead of suggesting an impossible plan.
* **views.py:** Validates input, calls the services, returns JSON, handles errors. **demo.html** displays the GeoJSON route and approximate station pins using Leaflet.

### Important limitations (explain these openly)

The employer CSV contains city/state/address and prices but no station GPS coordinates. City-centre locations are proxies; they are not exact station positions. Distances and fuel costs model the original route, **not real-world detours**, and median prices are supplied historical data, not live prices. The origin's initial fuel is priced using the cheapest listed station city within 10 miles (otherwise the nearest record). Estimates may be inaccurate, especially away from cities. A production version would enrich exact station coordinates offline from a licensed source, account for actual detours and starting fuel, and use a reliable private routing backend. The algorithm is cost-minimizing for the modeled candidate positions, not a guarantee of the cheapest real-world road journey. Map tiles are separate from the single routing API request.

### Dependencies and sources

- Django 6.1.4 (https://www.djangoproject.com/download/)
- Requests (https://requests.readthedocs.io/)
- OSRM route service: https://project-osrm.org/docs/v5.24.0/api/
- GeoNames US postal-code dataset https://download.geonames.org/export/zip/US.zip (CC BY 4.0; aggregated to city/state median coordinate, attribution in data/GEONAMES_LICENSE.txt).
- Leaflet and OpenStreetMap map tiles: https://leafletjs.com/ and https://www.openstreetmap.org/copyright

## 4. GitHub and Loom

Create a new repository in your own GitHub account. Before sharing, review the code and run the tests yourself. Do not publish the employer's supplied CSV or secrets publicly without permission. The .gitignore excludes the original price file; the employer can put their copy at data/fuel-prices.csv. The public repository and hosted preview intentionally omit the supplied CSV. If no CSV is present, the API uses clearly labeled fictional prices and stops for illustration only. For assessment results, put the original employer-provided file at data/fuel-prices.csv or set FUEL_PRICE_CSV to its private file path.

```powershell
git init
git add .
git commit -m "Add Django fuel route planner"
git branch -M main
git remote add origin YOUR_GITHUB_REPO_URL
git push -u origin main
```

Record a maximum five-minute Loom: show Postman request and JSON, then browser map, then code and tests. See LOOM_SCRIPT.txt for natural, simple English. Verify GitHub access and video permissions before sharing the links through the assessment questionnaire. No submission is made automatically.

## Deployment

Set DJANGO_DEBUG=0 on Render. The service runs with Gunicorn using config.wsgi:application and binds to PORT. The public preview uses synthetic fuel data unless the private data file is provided in the deployment environment.
