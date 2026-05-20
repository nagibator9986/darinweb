// Расчёт маршрута и стоимости при создании брони
(function () {
  const ctx = window.BOOK_CTX;
  const map = L.map("book-map").setView(ctx.base, 12);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
    { attribution: "© OpenStreetMap" }).addTo(map);

  const ICON_A = L.divIcon({ html: '<i class="bi bi-circle-fill" style="color:#22c55e;font-size:1.6rem"></i>', className: "" });
  const ICON_B = L.divIcon({ html: '<i class="bi bi-geo-alt-fill" style="color:#ef4444;font-size:1.8rem"></i>', className: "" });

  let markerA = null, markerB = null, line = null;

  const $ = (s) => document.getElementById(s);
  const out = {
    hours: $("r-hours"), cost: $("r-cost"),
    dist: $("r-dist"), dur: $("r-dur"),
    fuel: $("r-fuel"), co2: $("r-co2"), trees: $("r-trees"),
  };

  function setPickup(latlng) {
    if (markerA) map.removeLayer(markerA);
    markerA = L.marker(latlng, { icon: ICON_A, draggable: true }).addTo(map);
    markerA.on("dragend", e => onChange());
    $("pickup_lat").value = latlng.lat;
    $("pickup_lng").value = latlng.lng;
  }
  function setDropoff(latlng) {
    if (markerB) map.removeLayer(markerB);
    markerB = L.marker(latlng, { icon: ICON_B, draggable: true }).addTo(map);
    markerB.on("dragend", e => onChange());
    $("dropoff_lat").value = latlng.lat;
    $("dropoff_lng").value = latlng.lng;
  }

  // initial
  setPickup({ lat: ctx.base[0], lng: ctx.base[1] });

  map.on("click", e => {
    if (!markerA) return setPickup(e.latlng);
    if (!markerB || markerB._latlng.equals(markerA._latlng)) {
      setDropoff(e.latlng);
    } else {
      // если оба уже стоят, начинаем заново с пикапа
      if (markerB) { map.removeLayer(markerB); markerB = null; }
      setPickup(e.latlng);
    }
    onChange();
  });

  async function onChange() {
    if (!markerA || !markerB) return;
    const a = markerA.getLatLng(), b = markerB.getLatLng();
    $("pickup_lat").value = a.lat; $("pickup_lng").value = a.lng;
    $("dropoff_lat").value = b.lat; $("dropoff_lng").value = b.lng;

    const r = await AL.post("/api/route", {
      from_lat: a.lat, from_lng: a.lng, to_lat: b.lat, to_lng: b.lng,
    });
    if (r.error) return;

    if (line) map.removeLayer(line);
    line = L.polyline(r.coords, { color: "#4f46e5", weight: 5, opacity: .85 }).addTo(map);
    map.fitBounds(line.getBounds().pad(0.2));

    out.dist.textContent = r.distance_km.toFixed(1) + " км";
    out.dur.textContent = Math.round(r.duration_min) + " мин";

    const eco = await AL.get(`/api/eco/estimate?distance_km=${r.distance_km}&fuel=${ctx.fuel}&consumption=${ctx.consumption}`);
    out.co2.textContent = eco.co2_total_kg + " кг";
    out.trees.textContent = eco.trees_year_equivalent;
    out.fuel.textContent = AL.fmtMoney(eco.fuel_cost_estimate);

    recalcCost();
  }

  function parseDt(id) {
    const v = $(id)?.value;
    return v ? new Date(v) : null;
  }

  async function recalcCost() {
    const s = parseDt("start_at"), e = parseDt("end_at");
    if (!s || !e || e <= s) { out.hours.textContent = "—"; out.cost.textContent = "—"; return; }
    const hours = Math.max((e - s) / 3600000, 1);
    out.hours.textContent = hours.toFixed(1);
    try {
      const q = await AL.get(`/api/cars/${ctx.carId}/quote?start_at=${encodeURIComponent(s.toISOString().slice(0,16))}&end_at=${encodeURIComponent(e.toISOString().slice(0,16))}`);
      if (q.cost != null) out.cost.textContent = AL.fmtMoney(q.cost);
    } catch (e) {}
  }

  ["start_at", "end_at"].forEach(id => $(id)?.addEventListener("change", recalcCost));
  recalcCost();
})();
