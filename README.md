# Personalised Travel Itinerary Recommendation

A reconstruction of the documented academic project **An Adaptive Genetic Algorithm for Generating Personalised Travel Itinerary Recommendation**. The Django app stores destinations in SQLite, optimizes selected waypoints between fixed endpoints, and displays the itinerary and segment distances. The map-and-sidebar layout follows the workflow in the project report.

## Run on a Mac

From the folder containing `manage.py`, run these commands in Terminal. Python 3.10 or newer is required.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Click **Load sample itinerary**, then **Optimize route**. The sample contains five cities in India. You can also type a place name and its coordinates, save it, or remove individual saved places. The same city in both endpoint selectors creates a round trip. Saved places are scoped to the current browser session.

## Enable Google Maps

The built-in coordinate preview needs no API key. To select places on a live Google map or find their coordinates by address:

1. In a billing-enabled Google Cloud project, enable the [Maps JavaScript API](https://developers.google.com/maps/documentation/javascript/get-api-key) and [Geocoding API](https://developers.google.com/maps/documentation/javascript/geocoding).
2. Create a browser key, restrict its APIs to the services you use, and restrict the allowed website referrers to your local or deployed site. A browser key is visible to the client, so configure the restrictions before using it.
3. Set the key in the terminal where you start Django. Use a real map ID for deployment. The default demo ID is for local testing.

```bash
export GOOGLE_MAPS_KEY='your-restricted-browser-key'
# Optional: export GOOGLE_MAP_ID='your-map-id'
python manage.py runserver
```

For a driving overlay, also enable the Routes API and export `GOOGLE_ROAD_PREVIEW=1` before starting the server. The overlay follows the order computed by the genetic algorithm. Documentation: [Google Routes library](https://developers.google.com/maps/documentation/javascript/routes/overview).

## Algorithm

Each chromosome is a permutation of the selected waypoints. The start and end are fixed outside the chromosome. Fitness is the sum of great-circle distances between consecutive stops. The search uses tournament selection, two-point order crossover, swap mutation, and elitism. The mutation probability rises as the best distance stops improving. A fixed random seed makes a run reproducible. Results are heuristic estimates. The optimizer minimizes straight-line distance and does not guarantee the global optimum, road mileage, or travel time.

## Admin and tests

```bash
python manage.py createsuperuser
python manage.py test
```

Visit `/admin/` to inspect saved places as an administrator. Django tests cover place management, session isolation, CSRF, route selection, crossover, exact comparison for small cases, and a synthetic 15-stop case. The historical benchmark figures in the report are not reproduced by these tests.

## Add to GitHub

Extract this archive. Open the folder containing `manage.py` and `README.md`, then upload its contents to a **new** repository. In Finder press **Command + Shift + period** to show `.gitignore`. Use GitHub's **uploading an existing file** link, drag in the files and the `planner` directory, and commit the upload. GitHub hosts the source. Running Django requires a local or server-side Python environment.

The bundled settings are for local development. If deploying, configure `DJANGO_DEBUG=0`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, and production static-file hosting. See the [Django deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/).
