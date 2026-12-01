from itertools import pairwise

from django import forms
from django.conf import settings
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .models import Place
from .optimizer import kilometers, optimize

LIMIT = 25
DEMO = [
    ("Hyderabad", 17.385, 78.4867),
    ("Mumbai", 19.076, 72.8777),
    ("Panaji", 15.4909, 73.8278),
    ("Bengaluru", 12.9716, 77.5946),
    ("Chennai", 13.0827, 80.2707),
]


class PlaceForm(forms.Form):
    address = forms.CharField(label="Place name or address", max_length=500)
    lat = forms.DecimalField(label="Latitude", min_value=-90, max_value=90)
    long = forms.DecimalField(label="Longitude", min_value=-180, max_value=180)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("lat", "long"):
            self.fields[name].widget.attrs["step"] = "any"


def serialize(place):
    return {"id": place.pk, "name": place.address, "lat": place.lat, "lng": place.long}


@require_http_methods(["GET", "POST"])
def index(request):
    if not request.session.session_key:
        request.session.create()
    key = request.session.session_key
    saved = Place.objects.filter(session_key=key)
    places = {place.pk: place for place in saved}
    form = PlaceForm()
    error = ""
    route = []
    legs = []
    first = next(iter(places), None)
    start = end = first
    waypoints = set(places) - {first}
    status = 200

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "add":
            form = PlaceForm(request.POST)
            if len(places) >= LIMIT:
                error = f"You can save up to {LIMIT} places."
            elif form.is_valid():
                saved.create(session_key=key, **form.cleaned_data)
                return redirect("planner")
            else:
                status = 400
        elif action == "delete":
            place_id = request.POST.get("place")
            match = next((pk for pk in places if str(pk) == place_id), None)
            if match is None:
                error = "That place could not be found."
            else:
                saved.filter(pk=match).delete()
                return redirect("planner")
        elif action == "demo":
            if places:
                error = "The demo can be loaded when the saved places list is empty."
            else:
                Place.objects.bulk_create([
                    Place(session_key=key, address=name, lat=lat, long=lon) for name, lat, lon in DEMO
                ])
                return redirect("planner")
        elif action == "optimize":
            try:
                start = int(request.POST.get("start", ""))
                end = int(request.POST.get("end", ""))
                waypoints = set(map(int, request.POST.getlist("waypoints"))) - {start, end}
                selected = waypoints | {start, end}
                if not selected <= places.keys() or len(selected) < 2:
                    raise ValueError
            except ValueError:
                error = "Choose valid endpoints and at least two distinct places."
            else:
                coords = {pk: (places[pk].lat, places[pk].long) for pk in selected}
                order = optimize(coords, start, end, sorted(waypoints))
                route = [places[pk] for pk in order]
                legs = [
                    (places[a].address, places[b].address, kilometers(coords[a], coords[b]))
                    for a, b in pairwise(order)
                ]
        else:
            error = "Choose a valid planner action."

    return render(request, "planner/index.html", {
        "places": places.values(), "form": form, "error": error, "start": start, "end": end,
        "waypoints": waypoints, "route": route, "legs": legs,
        "total": sum(leg[2] for leg in legs),
        "map_key": settings.GOOGLE_MAPS_KEY, "map_id": settings.GOOGLE_MAP_ID,
        "road_preview": settings.GOOGLE_ROAD_PREVIEW,
        "map_data": {"places": [serialize(p) for p in places.values()], "route": [serialize(p) for p in route]},
    }, status=400 if error else status)
