// Карта поездки + GPS-трекинг
(function () {
  const ctx = window.TRIP_CTX;
  const map = L.map("trip-map").setView(ctx.pickup, 13);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
    { attribution: "© OpenStreetMap" }).addTo(map);

  // плановый маршрут
  if (ctx.routeCoords && ctx.routeCoords.length > 1) {
    const planned = L.polyline(ctx.routeCoords,
      { color: "#94a3b8", weight: 4, dashArray: "6 6" }).addTo(map);
    map.fitBounds(planned.getBounds().pad(0.2));
  }

  L.marker(ctx.pickup, {
    icon: L.divIcon({ html: '<i class="bi bi-circle-fill" style="color:#22c55e;font-size:1.6rem"></i>', className: "" })
  }).addTo(map).bindTooltip("Точка А");

  L.marker(ctx.dropoff, {
    icon: L.divIcon({ html: '<i class="bi bi-geo-alt-fill" style="color:#ef4444;font-size:1.8rem"></i>', className: "" })
  }).addTo(map).bindTooltip("Точка Б");

  // фактический трек
  let trackLine = null, carMarker = null;
  function renderGps(points) {
    if (!points.length) return;
    const coords = points.map(p => [p.lat, p.lng]);
    if (trackLine) map.removeLayer(trackLine);
    trackLine = L.polyline(coords, { color: "#4f46e5", weight: 5 }).addTo(map);
    const last = points[points.length - 1];
    if (carMarker) map.removeLayer(carMarker);
    carMarker = L.marker([last.lat, last.lng], {
      icon: L.divIcon({
        html: '<div style="background:#4f46e5;color:#fff;border-radius:50%;width:32px;height:32px;display:flex;align-items:center;justify-content:center;box-shadow:0 0 0 6px rgba(79,70,229,.25)"><i class="bi bi-car-front-fill"></i></div>',
        iconSize: [32, 32], className: "",
      })
    }).addTo(map).bindTooltip(`${Math.round(last.speed)} км/ч`);
  }

  if (ctx.gps && ctx.gps.length) renderGps(ctx.gps);

  // живое обновление при активной поездке
  if (ctx.status === "active") {
    setInterval(async () => {
      try {
        await AL.post(`/api/booking/${ctx.bookingId}/gps/tick`);
        const data = await AL.get(`/api/booking/${ctx.bookingId}/gps`);
        if (data.points) renderGps(data.points);
      } catch (e) { /* silent */ }
    }, 5000);
  }
})();
