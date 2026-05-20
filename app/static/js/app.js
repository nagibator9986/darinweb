// Глобальные хелперы
window.AL = {
  fmtMoney(v) {
    if (v == null) return "0 ₸";
    return Math.round(v).toLocaleString("ru-RU").replace(/,/g, " ") + " ₸";
  },
  csrf() {
    const m = document.querySelector('meta[name="csrf-token"]');
    return m ? m.content : "";
  },
  async post(url, data) {
    const r = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": AL.csrf() },
      body: JSON.stringify(data || {}),
    });
    return r.json();
  },
  async get(url) {
    const r = await fetch(url);
    return r.json();
  },
  haversineKm(a, b) {
    const R = 6371.0088;
    const dLat = (b[0] - a[0]) * Math.PI / 180;
    const dLng = (b[1] - a[1]) * Math.PI / 180;
    const lat1 = a[0] * Math.PI / 180, lat2 = b[0] * Math.PI / 180;
    const x = Math.sin(dLat / 2) ** 2 + Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLng / 2) ** 2;
    return 2 * R * Math.asin(Math.sqrt(x));
  },
};
