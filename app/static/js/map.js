/**
 * HealthGuard Interactive Facility Locator Map
 * Powered by Leaflet & OpenStreetMap with HTML5 Geolocation API
 */

let mapInstance = null;
let markersLayer = null;
let userMarker = null;

// Default center: Hyderabad, Telangana (17.3850, 78.4867)
let currentCoords = { lat: 17.3850, lng: 78.4867 };

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function sanitizePhone(phone) {
  if (!phone || phone === "N/A") return "";
  return String(phone).replace(/[^+\d\s\-()]/g, "");
}

function showLocationFeedback(message, level = "info") {
  const el = document.getElementById("locationFeedback");
  if (!el) return;
  el.className = `alert alert-${level} py-2 px-3 small mb-0 mt-2`;
  el.textContent = message;
}

document.addEventListener("DOMContentLoaded", function () {
  const mapElement = document.getElementById("leafletMap");
  if (!mapElement) return;

  initLeafletMap();
  setupLocationButton();
  setupFilterButtons();
  setupSearchInput();
});

function initLeafletMap() {
  mapInstance = L.map("leafletMap").setView([currentCoords.lat, currentCoords.lng], 12);

  // Add OpenStreetMap tile layer
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  }).addTo(mapInstance);

  markersLayer = L.layerGroup().addTo(mapInstance);

  // Respect initially selected filter and search query from server rendering
  const activeType = document.querySelector(".filter-btn.active")?.dataset.type || "all";
  const initialQuery = document.getElementById("facilitySearchInput")?.value.trim() || "";
  loadFacilities(currentCoords.lat, currentCoords.lng, activeType, initialQuery);
}

function getIconForType(type) {
  const iconMap = {
    hospital: "🏥",
    phc: "🏢",
    chc: "🏥",
    clinic: "🩺",
    pharmacy: "💊",
    emergency: "🚨"
  };
  const emoji = iconMap[type] || "📍";

  return L.divIcon({
    className: "custom-leaflet-marker",
    html: `<div style="background:white; border-radius:50%; width:34px; height:34px; display:flex; align-items:center; justify-content:center; box-shadow:0 3px 8px rgba(0,0,0,0.3); font-size:18px; border:2px solid #2c5aa0;">${emoji}</div>`,
    iconSize: [34, 34],
    iconAnchor: [17, 17]
  });
}

function loadFacilities(lat, lng, type, query) {
  const listContainer = document.getElementById("facilityListContainer");
  if (listContainer) {
    listContainer.innerHTML = '<div class="text-center p-4 text-muted"><div class="spinner-border text-primary spinner-border-sm mb-2" role="status"></div><br>Searching verified healthcare facilities...</div>';
  }

  let url = `/facilities/api/list?type=${encodeURIComponent(type || "all")}`;
  if (lat && lng) {
    url += `&lat=${lat}&lng=${lng}`;
  }
  if (query) {
    url += `&q=${encodeURIComponent(query)}`;
  }

  fetch(url)
    .then(async res => {
      const data = await res.json();
      if (!res.ok || !data.success) {
        throw new Error(data.error || "Unable to load facilities.");
      }
      return data;
    })
    .then(data => {
      markersLayer.clearLayers();
      if (!listContainer) return;

      if (!data.facilities || data.facilities.length === 0) {
        listContainer.innerHTML = '<div class="p-4 text-center text-muted">No healthcare facilities found matching your criteria. Try widening your search or selecting "All Facilities".</div>';
        return;
      }

      listContainer.innerHTML = "";
      const bounds = [];

      data.facilities.forEach(fac => {
        const lat = Number(fac.coordinates.lat);
        const lng = Number(fac.coordinates.lng);
        const safeName = escapeHtml(fac.name);
        const safeType = escapeHtml(fac.type);
        const safeTypeUpper = escapeHtml(String(fac.type || "").toUpperCase());
        const safeDistance = escapeHtml(fac.distance);
        const safeAddress = escapeHtml(fac.address);
        const safePhone = sanitizePhone(fac.phone);
        const callBtnPopup = safePhone
          ? `<a href="tel:${escapeHtml(safePhone)}" class="btn btn-sm btn-success" style="padding:2px 8px; font-size:11px;">📞 Call</a>`
          : "";
        const callBtnCard = safePhone
          ? `<a href="tel:${escapeHtml(safePhone)}" class="btn btn-outline-success">📞 Call</a>`
          : "";

        const marker = L.marker([lat, lng], {
          icon: getIconForType(fac.type)
        });

        const popupContent = `
          <div style="min-width: 200px;">
            <h6 style="margin:0 0 5px 0; color:#1e3a5f; font-weight:bold;">${safeName}</h6>
            <div style="font-size:12px; color:#666; margin-bottom:6px;">${safeTypeUpper} &bull; ${safeDistance}</div>
            <p style="font-size:12px; margin:0 0 8px 0;">${safeAddress}</p>
            <div style="display:flex; gap:6px; flex-wrap:wrap;">
              ${callBtnPopup}
              <a href="https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(lat)},${encodeURIComponent(lng)}" target="_blank" rel="noopener noreferrer" class="btn btn-sm btn-primary" style="padding:2px 8px; font-size:11px;">🗺️ Directions</a>
            </div>
          </div>
        `;
        marker.bindPopup(popupContent);
        markersLayer.addLayer(marker);
        bounds.push([lat, lng]);

        // Build list item card
        const card = document.createElement("div");
        card.className = `facility-card-item ${safeType}`;
        card.innerHTML = `
          <div class="d-flex justify-content-between align-items-start">
            <h6 class="mb-1 text-primary fw-bold">${safeName}</h6>
            <span class="badge bg-light text-dark text-uppercase" style="font-size:0.75rem;">${safeTypeUpper}</span>
          </div>
          <div class="text-muted small mb-2">${safeAddress}</div>
          <div class="d-flex justify-content-between align-items-center mt-2">
            <span class="fw-bold text-success small">📍 ${safeDistance}</span>
            <div class="btn-group btn-group-sm">
              ${callBtnCard}
              <a href="https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(lat)},${encodeURIComponent(lng)}" target="_blank" rel="noopener noreferrer" class="btn btn-outline-primary">🗺️ Directions</a>
            </div>
          </div>
        `;

        card.addEventListener("click", () => {
          mapInstance.flyTo([lat, lng], 15);
          marker.openPopup();
        });

        listContainer.appendChild(card);
      });

      if (bounds.length > 0) {
        mapInstance.fitBounds(bounds, { padding: [30, 30] });
      }
    })
    .catch(err => {
      console.error("Facility loading error:", err);
      if (listContainer) {
        listContainer.innerHTML = '<div class="p-3 text-center text-danger">Unable to load facilities right now. Please check your connection.</div>';
      }
    });
}

function setupLocationButton() {
  const btn = document.getElementById("useLocationBtn");
  if (!btn) return;

  btn.addEventListener("click", () => {
    if (!navigator.geolocation) {
      showLocationFeedback("Geolocation is not supported by your browser. Please search manually by district or town.", "warning");
      return;
    }

    btn.disabled = true;
    btn.innerHTML = '⏳ Locating...';

    navigator.geolocation.getCurrentPosition(
      (pos) => {
        currentCoords.lat = pos.coords.latitude;
        currentCoords.lng = pos.coords.longitude;

        if (userMarker) {
          mapInstance.removeLayer(userMarker);
        }

        userMarker = L.circleMarker([currentCoords.lat, currentCoords.lng], {
          radius: 8,
          fillColor: "#007bff",
          color: "#fff",
          weight: 3,
          opacity: 1,
          fillOpacity: 0.9
        }).addTo(mapInstance).bindPopup("<b>Your Current Location</b>").openPopup();

        mapInstance.flyTo([currentCoords.lat, currentCoords.lng], 13);
        
        btn.disabled = false;
        btn.innerHTML = '📍 Location Found';
        showLocationFeedback("Showing verified facilities sorted by distance from your location.", "success");

        // Reload facilities around user coordinates
        const activeType = document.querySelector(".filter-btn.active")?.dataset.type || "all";
        const query = document.getElementById("facilitySearchInput")?.value || "";
        loadFacilities(currentCoords.lat, currentCoords.lng, activeType, query);
      },
      (err) => {
        btn.disabled = false;
        btn.innerHTML = '📍 Use My Location';
        let msg = "Location permission was denied. Search by town or district instead.";
        if (err.code === 2) msg = "Location unavailable. Please search manually.";
        if (err.code === 3) msg = "Location request timed out. Please try again.";
        showLocationFeedback(msg, "warning");
      },
      { timeout: 10000, enableHighAccuracy: true }
    );
  });
}

function setupFilterButtons() {
  const buttons = document.querySelectorAll(".filter-btn");
  buttons.forEach(btn => {
    btn.addEventListener("click", () => {
      buttons.forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      const type = btn.dataset.type;
      const query = document.getElementById("facilitySearchInput")?.value || "";
      loadFacilities(currentCoords.lat, currentCoords.lng, type, query);
    });
  });
}

function setupSearchInput() {
  const input = document.getElementById("facilitySearchInput");
  const searchBtn = document.getElementById("facilitySearchBtn");
  if (!input) return;

  const handleSearch = () => {
    const q = input.value.trim();
    const activeType = document.querySelector(".filter-btn.active")?.dataset.type || "all";
    loadFacilities(currentCoords.lat, currentCoords.lng, activeType, q);
  };

  if (searchBtn) searchBtn.addEventListener("click", handleSearch);
  input.addEventListener("keyup", (e) => {
    if (e.key === "Enter") handleSearch();
  });
}
