// Открытый планировщик маршрутов
(function () {
  const map = L.map("planner-map").setView([43.2389, 76.8897], 12);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
    { attribution: "© OpenStreetMap" }).addTo(map);

  let mA = null, mB = null, line = null;
  const ICON_A = L.divIcon({ html: '<i class="bi bi-circle-fill" style="color:#22c55e;font-size:1.6rem"></i>', className: "" });
  const ICON_B = L.divIcon({ html: '<i class="bi bi-geo-alt-fill" style="color:#ef4444;font-size:1.8rem"></i>', className: "" });

  const $ = id => document.getElementById(id);

  function clear() {
    if (mA) map.removeLayer(mA); mA = null;
    if (mB) map.removeLayer(mB); mB = null;
    if (line) map.removeLayer(line); line = null;
    ["rp-dist","rp-time","rp-fuel-cost","rp-co2","rp-grade","rp-trees"].forEach(i => $(i).textContent = "—");
  }

  map.on("click", e => {
    if (!mA) { mA = L.marker(e.latlng, { icon: ICON_A, draggable:true }).addTo(map); mA.on("dragend", calc); }
    else if (!mB) { mB = L.marker(e.latlng, { icon: ICON_B, draggable:true }).addTo(map); mB.on("dragend", calc); calc(); }
    else clear();
  });

  $("rp-clear").addEventListener("click", clear);
  $("rp-calc").addEventListener("click", calc);

  async function calc() {
    if (!mA || !mB) return;
    const a = mA.getLatLng(), b = mB.getLatLng();
    const r = await AL.post("/api/route", {
      from_lat: a.lat, from_lng: a.lng, to_lat: b.lat, to_lng: b.lng,
    });
    if (r.error) return;
    if (line) map.removeLayer(line);
    line = L.polyline(r.coords, { color: "#4f46e5", weight: 5 }).addTo(map);
    map.fitBounds(line.getBounds().pad(0.2));

    $("rp-dist").textContent = r.distance_km.toFixed(1) + " км";
    $("rp-time").textContent = Math.round(r.duration_min) + " мин";

    const fuel = $("rp-fuel").value;
    const cons = parseFloat($("rp-cons").value || 0);
    const eco = await AL.get(`/api/eco/estimate?distance_km=${r.distance_km}&fuel=${fuel}&consumption=${cons}`);
    $("rp-co2").textContent = eco.co2_total_kg + " кг";
    $("rp-grade").textContent = eco.eco_class;
    $("rp-trees").textContent = eco.trees_year_equivalent;
    $("rp-fuel-cost").textContent = AL.fmtMoney(eco.fuel_cost_estimate);
  }
})();
