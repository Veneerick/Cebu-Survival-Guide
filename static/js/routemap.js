/* Leaflet route map for the Transportation pages. Data comes from {{ map_data|json_script }}.
   Map data (c) OpenStreetMap contributors. */
(function () {
  var el = document.getElementById('route-map');
  var dataEl = document.getElementById('map-data');
  if (!el || !dataEl || typeof L === 'undefined') return;
  var data = JSON.parse(dataEl.textContent);
  var detail = el.dataset.detail === '1';

  var map = L.map(el, { scrollWheelZoom: false }).setView([10.3157, 123.8854], 12);
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    referrerPolicy: 'strict-origin-when-cross-origin',   // OSM tile servers require a Referer
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  }).addTo(map);
  map.on('focus', function () { map.scrollWheelZoom.enable(); });
  map.on('blur', function () { map.scrollWheelZoom.disable(); });

  var bounds = L.latLngBounds([]);
  var selectedBounds = L.latLngBounds([]);

  data.routes.forEach(function (r) {
    var isSel = r.code === data.selected;
    (r.segments || []).forEach(function (seg) {
      if (!isSel && detail) return;
      // dark casing under the colour line, like the original design
      L.polyline(seg, { color: '#111', weight: isSel ? 9 : 6, opacity: isSel ? 1 : 0.5 }).addTo(map);
      var approx = r.kind === 'straight';   // straight lines between stops are only approximate: draw them dashed
      var line = L.polyline(seg, { color: r.color, weight: isSel ? 6 : 4, opacity: isSel ? 1 : 0.7, dashArray: approx ? '8 10' : null }).addTo(map);
      line.bindTooltip(r.code + ': ' + r.start + ' to ' + r.end + (approx ? ' (approximate path)' : ''), { sticky: true });
      if (!detail) line.on('click', function () { window.location.search = '?route=' + encodeURIComponent(r.code); });
      bounds.extend(line.getBounds());
      if (isSel) selectedBounds.extend(line.getBounds());
    });
    if (isSel || !detail) {
      (r.stops || []).forEach(function (s) {
        if (!isSel) return;
        var m = L.marker([s.lat, s.lon], {
          icon: L.divIcon({ className: 'stop-dot', iconSize: [14, 14], iconAnchor: [7, 7] })
        }).addTo(map);
        m.bindTooltip(s.n + '. ' + s.name);
        selectedBounds.extend([s.lat, s.lon]);
      });
    }
  });

  (data.landmarks || []).forEach(function (l) {
    var mk = L.circleMarker([l.lat, l.lon], { radius: 7, color: '#111', weight: 3, fillColor: l.url ? '#ff0009' : '#f9e901', fillOpacity: 1 })
      .addTo(map).bindTooltip(l.name);
    if (l.url) mk.on('click', function () { window.location.href = l.url; });   // places link to their detail page
  });

  var fit = selectedBounds.isValid() ? selectedBounds : bounds;
  if (fit.isValid()) map.fitBounds(fit, { padding: [30, 30] });
  setTimeout(function () { map.invalidateSize(); }, 200);

  // ---- "Locate me": show your position and the nearest stops ----
  var btn = document.getElementById('locate-btn');
  var out = document.getElementById('nearest');
  var me = null;
  function dist(a, b) { // haversine, metres
    var R = 6371000, rad = Math.PI / 180;
    var dLat = (b[0] - a[0]) * rad, dLon = (b[1] - a[1]) * rad;
    var h = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
            Math.cos(a[0] * rad) * Math.cos(b[0] * rad) * Math.sin(dLon / 2) * Math.sin(dLon / 2);
    return 2 * R * Math.asin(Math.sqrt(h));
  }
  function say(html) { if (out) out.innerHTML = html; }
  function esc(t) { var d = document.createElement('div'); d.textContent = t; return d.innerHTML; }
  if (btn) btn.addEventListener('click', function () {
    if (!navigator.geolocation) { say('<p class="map-status">Your browser does not support location.</p>'); return; }
    say('<p class="map-status">Finding you...</p>');
    navigator.geolocation.getCurrentPosition(function (pos) {
      var here = [pos.coords.latitude, pos.coords.longitude];
      if (me) map.removeLayer(me);
      me = L.marker(here, { icon: L.divIcon({ className: 'me-dot', iconSize: [18, 18], iconAnchor: [9, 9] }) })
        .addTo(map).bindTooltip('You are here');
      var all = [];
      data.routes.forEach(function (r) {
        (r.stops || []).forEach(function (s) { all.push({ s: s, code: r.code, d: dist(here, [s.lat, s.lon]) }); });
      });
      all.sort(function (a, b) { return a.d - b.d; });
      var seen = {}, top = [];
      all.forEach(function (x) { var k = x.code + '|' + x.s.name; if (!seen[k] && top.length < 5) { seen[k] = 1; top.push(x); } });
      if (!top.length) { say('<p class="map-status">No stops with map coordinates yet.</p>'); map.setView(here, 15); return; }
      var far = top[0].d > 5000;
      say('<b>Nearest stops</b>' + (far ? '<p class="map-status">You appear to be far from the mapped routes.</p>' : '') +
        '<ul class="nearest-list">' + top.map(function (x) {
          var m = x.d < 1000 ? Math.round(x.d) + ' m' : (x.d / 1000).toFixed(1) + ' km';
          return '<li><a href="?route=' + encodeURIComponent(x.code) + '">' + esc(x.code) + '</a> ' + esc(x.s.name) + ' (' + m + ')</li>';
        }).join('') + '</ul>');
      var b = L.latLngBounds([here]); top.forEach(function (x) { b.extend([x.s.lat, x.s.lon]); });
      map.fitBounds(b, { padding: [40, 40], maxZoom: 16 });
    }, function (err) {
      say('<p class="map-status">' + (err.code === 1 ? 'Location permission was denied.' : 'Could not get your location.') + '</p>');
    }, { enableHighAccuracy: true, timeout: 10000 });
  });
})();
