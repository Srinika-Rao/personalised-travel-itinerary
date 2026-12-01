"use strict";

const layout = document.querySelector(".layout");
const { places, route } = JSON.parse(document.querySelector("#map-data").textContent);
const preview = document.querySelector("#schematic");
const status = document.querySelector("#map-status");
const mapElement = document.querySelector("#google-map");
const fields = {
  name: document.querySelector("#id_address"),
  lat: document.querySelector("#id_lat"),
  lng: document.querySelector("#id_long"),
};

function updateWaypoints() {
  const endpoints = [document.querySelector("#start")?.value, document.querySelector("#end")?.value];
  document.querySelectorAll("[data-waypoint]").forEach((box) => {
    box.disabled = endpoints.includes(box.value);
  });
}
document.querySelectorAll("#start, #end").forEach((el) => el.addEventListener("change", updateWaypoints));
updateWaypoints();

function drawPreview() {
  if (!places.length) {
    preview.textContent = "Your saved places will appear here.";
    return;
  }
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 600 450");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", "Schematic showing saved places and route order");
  function shape(tag, attrs, text) {
    const node = document.createElementNS(ns, tag);
    Object.entries(attrs).forEach(([key, value]) => node.setAttribute(key, value));
    if (text) node.textContent = text;
    svg.append(node);
  }
  const xs = places.map((p) => p.lng);
  const ys = places.map((p) => p.lat);
  const scale = Math.min(460 / (Math.max(...xs) - Math.min(...xs) || 1),
    330 / (Math.max(...ys) - Math.min(...ys) || 1));
  const midX = (Math.min(...xs) + Math.max(...xs)) / 2;
  const midY = (Math.min(...ys) + Math.max(...ys)) / 2;
  const x = (p) => 300 + (p.lng - midX) * scale;
  const y = (p) => 225 - (p.lat - midY) * scale;
  if (route.length) {
    shape("polyline", { points: route.map((p) => [x(p), y(p)].join(",")).join(" "),
      fill: "none", stroke: "#146679", "stroke-width": 4 });
  }
  places.forEach((p) => {
    shape("circle", { cx: x(p), cy: y(p), r: 6, fill: "#b64024", stroke: "white", "stroke-width": 2 });
    shape("text", { x: x(p), y: y(p) - 12, "text-anchor": "middle", fill: "#162d37" }, p.name.slice(0, 28));
  });
  preview.append(svg);
}

drawPreview();

async function showGoogleMap() {
  const { Map, Polyline } = await google.maps.importLibrary("maps");
  const { AdvancedMarkerElement } = await google.maps.importLibrary("marker");
  const { Geocoder } = await google.maps.importLibrary("geocoding");
  const geocoder = new Geocoder();
  mapElement.hidden = false;
  const map = new Map(mapElement, {
    center: { lat: 17.385, lng: 78.4867 }, zoom: 5, mapId: layout.dataset.mapId,
    streetViewControl: false, clickableIcons: false,
  });
  const bounds = new google.maps.LatLngBounds();
  places.forEach((p) => {
    const position = { lat: p.lat, lng: p.lng };
    const number = route.findIndex((stop) => stop.id === p.id) + 1;
    new AdvancedMarkerElement({ map, position, title: number ? `${number}. ${p.name}` : p.name });
    bounds.extend(position);
  });
  if (places.length === 1) {
    map.setCenter({ lat: places[0].lat, lng: places[0].lng });
    map.setZoom(12);
  } else if (places.length) {
    map.fitBounds(bounds, 50);
  }
  preview.hidden = true;
  status.textContent = "Click the map or search for an address to add a place.";
  const search = document.querySelector("#geocode");

  function coordinates(point) {
    fields.lat.value = point.lat().toFixed(6);
    fields.lng.value = point.lng().toFixed(6);
  }

  search.disabled = false;
  search.addEventListener("click", async () => {
    const address = fields.name.value.trim();
    if (!address) {
      status.textContent = "Enter a place name or address first.";
      fields.name.focus();
      return;
    }
    try {
      const { results } = await geocoder.geocode({ address });
      const result = results[0];
      coordinates(result.geometry.location);
      map.setCenter(result.geometry.location);
      map.setZoom(12);
      status.textContent = "Coordinates found. Select Save place to keep them.";
    } catch {
      status.textContent = "Address lookup failed. Try a more specific address or enter coordinates.";
    }
  });

  map.addListener("click", ({ latLng }) => {
    if (!latLng) return;
    coordinates(latLng);
    status.textContent = "Coordinates selected. Name the place and save it.";
  });

  if (!route.length) return;
  const direct = new Polyline({
    path: route.map(({ lat, lng }) => ({ lat, lng })),
    strokeColor: "#146679", strokeWeight: 4, geodesic: true, map,
  });
  status.textContent = "Route order shown as straight-line connections.";
  if (layout.dataset.roadPreview !== "true") return;
  try {
    const { Route } = await google.maps.importLibrary("routes");
    const positions = route.map(({ lat, lng }) => ({ lat, lng }));
    const { routes } = await Route.computeRoutes({
      origin: positions[0], destination: positions.at(-1), travelMode: "DRIVING",
      intermediates: positions.slice(1, -1).map((location) => ({ location })),
      fields: ["path"],
    });
    if (!routes?.length) return;
    routes[0].createPolylines().forEach((polyline) => polyline.setMap(map));
    direct.setMap(null);
    status.textContent = "Driving preview follows the optimized stop order. Segment estimates use straight-line distances.";
  } catch {
    status.textContent = "Driving preview unavailable. Showing straight-line connections.";
  }
}

function mapUnavailable() {
  mapElement.hidden = true;
  preview.hidden = false;
  const search = document.querySelector("#geocode");
  if (search) search.disabled = true;
  status.textContent = "Google Maps is unavailable. Use the coordinate preview and enter coordinates manually.";
}

if (layout.dataset.mapKey) {
  window.gm_authFailure = mapUnavailable;
  window.initItineraryMap = () => showGoogleMap().catch(mapUnavailable);
  const script = document.createElement("script");
  const params = new URLSearchParams({
    key: layout.dataset.mapKey, callback: "initItineraryMap", loading: "async", v: "weekly",
  });
  script.src = `https://maps.googleapis.com/maps/api/js?${params}`;
  script.async = true;
  script.onerror = mapUnavailable;
  document.head.append(script);
}
