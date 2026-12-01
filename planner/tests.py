from itertools import pairwise, permutations
from random import Random

from django.test import Client, TestCase

from .models import Place
from .optimizer import crossover, kilometers, optimize


class OptimizerTests(TestCase):
    def test_crossover_preserves_unique_stops(self):
        rng = Random(4)
        for _ in range(40):
            self.assertCountEqual(crossover((1, 2, 3, 4), (3, 2, 4, 1), rng), [1, 2, 3, 4])

    def test_open_and_closed_routes_match_small_exact_baseline(self):
        points = {1: (0, 0), 2: (0, 1), 3: (1, 1), 4: (1, 0), 5: (2, 0)}

        def distance(tour):
            return sum(kilometers(points[a], points[b]) for a, b in pairwise(tour))

        for end in (1, 5):
            middle = sorted(set(points) - {1, end})
            route = optimize(points, 1, end, middle)
            exact = min(distance((1, *p, end)) for p in permutations(middle))
            self.assertEqual((route[0], route[-1]), (1, end))
            self.assertCountEqual(route[1:-1], middle)
            self.assertAlmostEqual(distance(route), exact)

    def test_reproducible_fifteen_stop_route(self):
        rng = Random(42)
        points = {i: (rng.uniform(8, 32), rng.uniform(70, 86)) for i in range(15)}
        result = optimize(points, 0, 0, range(1, 15))
        self.assertEqual(result, optimize(points, 0, 0, range(1, 15)))
        self.assertEqual((result[0], result[-1]), (0, 0))
        self.assertCountEqual(result[1:-1], range(1, 15))


class PlannerTests(TestCase):
    def test_add_validate_and_remove_place(self):
        url = "/"
        invalid = {"action": "add", "address": "Hyderabad", "lat": 100, "long": 78.48}
        self.assertEqual(self.client.post(url, invalid).status_code, 400)
        self.assertFalse(Place.objects.exists())
        self.assertRedirects(self.client.post(url, {**invalid, "lat": 17.38}), url)
        place = Place.objects.get()
        self.assertContains(self.client.get(url), "Hyderabad")
        self.assertNotContains(Client().get(url), "Hyderabad")
        self.assertEqual(Client().post(url, {"action": "delete", "place": place.pk}).status_code, 400)
        self.assertRedirects(self.client.post(url, {"action": "delete", "place": place.pk}), url)
        self.assertFalse(Place.objects.exists())

    def test_demo_route_and_invalid_endpoints(self):
        self.assertRedirects(self.client.post("/", {"action": "demo"}), "/")
        ids = list(Place.objects.values_list("pk", flat=True))
        self.assertEqual(len(ids), 5)
        form = {"action": "optimize", "start": ids[0], "end": ids[0], "waypoints": ids[1:]}
        response = self.client.post("/", form)
        self.assertContains(response, "Route segments")
        self.assertEqual(len(response.context["legs"]), 5)
        self.assertEqual(self.client.post("/", {**form, "end": -1}).status_code, 400)

    def test_csrf_protects_place_changes(self):
        response = Client(enforce_csrf_checks=True).post("/", {"action": "demo"})
        self.assertEqual(response.status_code, 403)
