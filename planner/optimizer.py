"""Genetic search over waypoint permutations with fixed route endpoints."""
from itertools import pairwise
from math import asin, cos, radians, sin, sqrt
from random import Random


def kilometers(a, b):
    lat1, lon1, lat2, lon2 = map(radians, (*a, *b))
    h = sin((lat2 - lat1) / 2)**2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2)**2
    return 6371.0088 * 2 * asin(min(1.0, sqrt(h)))


def crossover(first, second, rng):
    """Preserve a two-point window and fill other slots in the second parent's order."""
    left, right = sorted(rng.sample(range(len(first) + 1), 2))
    window = first[left:right]
    remaining = [gene for gene in second if gene not in window]
    return tuple(remaining[:left]) + window + tuple(remaining[left:])


def optimize(points, start, end, waypoints, *, seed=42, generations=180):
    waypoints = tuple(waypoints)
    matrix = {
        (i, j): kilometers(a, b)
        for i, a in points.items()
        for j, b in points.items()
    }

    def length(chromosome):
        return sum(matrix[a, b] for a, b in pairwise((start, *chromosome, end)))

    if len(waypoints) < 2:
        return (start, *waypoints, end)

    rng = Random(seed)
    size = max(24, len(waypoints) * 3)
    population = [waypoints] + [tuple(rng.sample(waypoints, len(waypoints))) for _ in range(size - 1)]
    best = min(population, key=length)
    best_length = length(best)
    stagnant = 0

    for _ in range(generations):
        scored = {tour: length(tour) for tour in population}

        def select():
            return min(rng.sample(population, 4), key=scored.__getitem__)

        # Increase mutation after several generations without an improvement.
        mutation_rate = min(0.65, 0.12 + 0.02 * stagnant)
        children = [best]
        for _ in range(size - 1):
            child = crossover(select(), select(), rng)
            if rng.random() < mutation_rate:
                swapped = list(child)
                a, b = rng.sample(range(len(swapped)), 2)
                swapped[a], swapped[b] = swapped[b], swapped[a]
                child = tuple(swapped)
            children.append(child)

        candidate = min(children, key=length)
        candidate_length = length(candidate)
        if candidate_length < best_length - 1e-9:
            best, best_length, stagnant = candidate, candidate_length, 0
        else:
            stagnant += 1
        population = children

    return (start, *best, end)
