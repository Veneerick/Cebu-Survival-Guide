/* Maps for the Services "places" pages. Map data (c) OpenStreetMap contributors. */
(function () {
  var dataEl = document.getElementById('places-data');
  var el = document.getElementById('places-map') || document.getElementById('place-map');
  if (!dataEl || !el || typeof L === 'undefined') return;
  var data = JSON.parse(dataEl.textContent);
  var map = L.map(el, { scrollWheelZoom: false }).setView([10.3157, 123.8854], 12);
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19, referrerPolicy: 'strict-origin-when-cross-origin', attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  }).addTo(map);
  map.on('focus', function () { map.scrollWheelZoom.enable(); });
  map.on('blur', function () { map.scrollWheelZoom.disable(); });
  var pin = function () { return L.divIcon({ className: 'place-pin', iconSize: [18, 18], iconAnchor: [9, 9] }); };
  var bounds = L.latLngBounds([]);

  if (data.place) {                                   // detail page: this place + nearby stops
    if (data.place.lat != null) {
      L.marker([data.place.lat, data.place.lon], { icon: pin() }).addTo(map).bindTooltip(data.place.name, { permanent: false });
      bounds.extend([data.place.lat, data.place.lon]);
    }
    (data.stops || []).forEach(function (s) {
      L.marker([s.lat, s.lon], { icon: L.divIcon({ className: 'stop-dot', iconSize: [14, 14], iconAnchor: [7, 7] }) })
        .addTo(map).bindTooltip(s.code + ' · ' + s.name);
      bounds.extend([s.lat, s.lon]);
    });
    if (bounds.isValid()) map.fitBounds(bounds, { padding: [40, 40], maxZoom: 17 });
  } else {                                            // list page: all places, click to open
    (data.places || []).forEach(function (p) {
      var m = L.marker([p.lat, p.lon], { icon: pin() }).addTo(map);
      m.bindTooltip(p.name);
      m.on('click', function () { window.location.href = p.url; });
      bounds.extend([p.lat, p.lon]);
    });
    if (bounds.isValid()) map.fitBounds(bounds, { padding: [30, 30], maxZoom: 15 });
  }
  setTimeout(function () { map.invalidateSize(); }, 200);

  // ---- "Nearest": sort the list by distance from the visitor ----
  var btn = document.getElementById('nearest-btn');
  var status = document.getElementById('nearest-status');
  var list = document.getElementById('place-list');
  function dist(a, b) {
    var R = 6371000, rad = Math.PI / 180, dLat = (b[0] - a[0]) * rad, dLon = (b[1] - a[1]) * rad;
    var h = Math.sin(dLat / 2) * Math.sin(dLat / 2) + Math.cos(a[0] * rad) * Math.cos(b[0] * rad) * Math.sin(dLon / 2) * Math.sin(dLon / 2);
    return 2 * R * Math.asin(Math.sqrt(h));
  }
  if (btn && list) btn.addEventListener('click', function () {
    if (!navigator.geolocation) { status.textContent = 'Your browser does not support location.'; return; }
    status.textContent = 'Finding you...';
    navigator.geolocation.getCurrentPosition(function (pos) {
      var here = [pos.coords.latitude, pos.coords.longitude];
      var items = Array.prototype.slice.call(list.querySelectorAll('li'));
      items.forEach(function (li) {
        var d = li.dataset.lat ? dist(here, [parseFloat(li.dataset.lat), parseFloat(li.dataset.lon)]) : Infinity;
        li._d = d;
        var out = li.querySelector('.dist');
        if (out) out.textContent = d === Infinity ? '' : (d < 1000 ? Math.round(d) + ' m away' : (d / 1000).toFixed(1) + ' km away');
      });
      items.sort(function (a, b) { return a._d - b._d; }).forEach(function (li) { list.appendChild(li); });
      L.marker(here, { icon: L.divIcon({ className: 'me-dot', iconSize: [18, 18], iconAnchor: [9, 9] }) }).addTo(map).bindTooltip('You are here');
      status.textContent = 'Sorted by distance from you.';
    }, function (err) {
      status.textContent = err.code === 1 ? 'Location permission was denied.' : 'Could not get your location.';
    }, { enableHighAccuracy: true, timeout: 10000 });
  });
})();
