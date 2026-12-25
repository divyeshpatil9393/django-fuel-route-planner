from django.test import SimpleTestCase
from unittest.mock import patch
from fuel.planner import optimize, corridor_stations
from fuel.data import resolve, stations

class FuelTests(SimpleTestCase):
    def test_short_route(self):
        stops,cost=optimize(100,[],3.0,"start")
        self.assertEqual(cost,30)
        self.assertEqual(stops[0]["gallons"],10)

    def test_cheaper_station(self):
        stops,cost=optimize(600,[{"name":"Cheap","mile":300,"price_per_gallon":2.0}],4.0,"start")
        self.assertEqual(cost,180)
        self.assertEqual([x["gallons"] for x in stops],[30,30])

    def test_expensive_station_fills_first(self):
        stops,cost=optimize(600,[{"name":"Expensive","mile":300,"price_per_gallon":4.0}],2.0,"start")
        self.assertEqual([x["gallons"] for x in stops],[50,10])
        self.assertEqual(cost,140)

    def test_no_reachable_stop(self):
        with self.assertRaises(ValueError):
            optimize(501,[],3,"start")

    def test_coords(self):
        self.assertEqual(len(resolve("Chicago, IL")),2)
        self.assertGreater(len(stations()),5000)

    def test_invalid_request(self):
        res=self.client.post("/api/route/",{"start":"Paris","finish":"Chicago, IL"},content_type="application/json")
        self.assertEqual(res.status_code,400)

    @patch("fuel.views.road_route")
    def test_api_response(self, mock_route):
        mock_route.return_value={"distance_miles":50,"duration_hours":1,
            "geometry":{"type":"LineString","coordinates":[[-87.68,41.85],[-87.1,41.7]]}}
        response=self.client.post("/api/route/",{"start":"Chicago, IL","finish":"Gary, IN"},content_type="application/json")
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()["gallons_required"],5)
        self.assertEqual(mock_route.call_count,1)
