// Карта парка для админа
(function () {
  const cars = window.FLEET_INITIAL || [];
  const map = L.map("fleet-map").setView([43.2389, 76.8897], 11);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
    { attribution: "© OpenStreetMap" }).addTo(map);

  const STATUS_COLOR = { available:"#22c55e", rented:"#4f46e5", maintenance:"#f59e0b", retired:"#94a3b8" };
  const markers = {};

  function makeIcon(c) {
    const color = STATUS_COLOR[c.status] || "#64748b";
    return L.divIcon({
      html: `<div style="background:${color};color:#fff;border-radius:50%;width:34px;height:34px;display:flex;align-items:center;justify-content:center;box-shadow:0 0 0 5px ${color}33"><i class="bi bi-car-front-fill"></i></div>`,
      iconSize:[34,34], className:""
    });
  }
  function popup(c) {
    return `<b>${c.title}</b><br>${c.plate}<br>Статус: ${c.status}<br>Эко: ${c.eco}`;
  }

  function render(list) {
    list.forEach(c => {
      if (!c.lat || !c.lng) return;
      if (markers[c.id]) markers[c.id].setLatLng([c.lat, c.lng]);
      else markers[c.id] = L.marker([c.lat, c.lng], { icon: makeIcon(c) }).addTo(map).bindPopup(popup(c));
    });
    if (list.length && !window._fitted) {
      const pts = list.filter(c => c.lat && c.lng).map(c => [c.lat, c.lng]);
      if (pts.length) { map.fitBounds(pts, { padding:[40,40] }); window._fitted = true; }
    }
  }
  render(cars);

  setInterval(async () => {
    try {
      const list = await AL.get("/api/fleet/locations");
      render(list);
    } catch (e) {}
  }, 10000);
})();
