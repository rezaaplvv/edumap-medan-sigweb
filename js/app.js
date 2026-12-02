/* ==========================================================================
   EduMap Medan — WebGIS Interaktif & Dashboard Audit Kualitas Data Spasial
   Mahasiswa : Reza Pahlepi (NIM: 241712010)
   Prodi     : D3 Teknik Informatika, Universitas Sumatera Utara
   ========================================================================== */

(function () {
  "use strict";

  const MEDAN_CENTER = [3.5952, 98.6722];
  const MEDAN_ZOOM = 12;
  const EARTH_RADIUS_M = 6371008.8;
  const VECTOR_EXAGGERATION = 80; // Pembesaran visual 80x agar vektor sub-meter terlihat jelas di skala kota

  const JENJANG_COLORS = {
    SD: "#2563eb",
    SMP: "#d97706",
    "SMA/SMK": "#7c3aed",
  };

  const state = {
    schools: [],
    filteredSchools: [],
    audit: null,
    map: null,
    baseLayers: {},
    layers: {
      SD: null,
      SMP: null,
      "SMA/SMK": null,
      errorVectors: null,
      tools: null,
    },
    layerControl: null,
    markersById: new Map(),
    errorMarkersById: new Map(),
    activeTool: null, // 'locate' | 'distance' | 'area' | null
    measurePoints: [],
    charts: {
      dimensions: null,
      residual: null,
    },
    simDimensions: [],
    cmMatrix: [
      [32, 2, 1],
      [3, 29, 2],
      [1, 2, 28],
    ],
  };

  // =========================================================================
  // Utilities: Formatting, Haversine, Spherical Shoelace, SVG Icons
  // =========================================================================
  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatNum(val, decimals = 2) {
    return Number(val).toFixed(decimals);
  }

  function formatDistance(meters) {
    if (meters >= 1000) {
      return `${(meters / 1000).toFixed(2)} km (${Math.round(meters).toLocaleString("id-ID")} m)`;
    }
    return `${meters.toFixed(1)} m`;
  }

  function formatArea(sqMeters) {
    if (sqMeters >= 1000000) {
      return `${(sqMeters / 1000000).toFixed(3)} km² (${Math.round(sqMeters).toLocaleString("id-ID")} m²)`;
    }
    if (sqMeters >= 10000) {
      return `${(sqMeters / 10000).toFixed(2)} ha (${Math.round(sqMeters).toLocaleString("id-ID")} m²)`;
    }
    return `${sqMeters.toFixed(1)} m²`;
  }

  function haversineDistance(lat1, lng1, lat2, lng2) {
    const toRad = (deg) => (deg * Math.PI) / 180;
    const dLat = toRad(lat2 - lat1);
    const dLng = toRad(lng2 - lng1);
    const a =
      Math.sin(dLat / 2) * Math.sin(dLat / 2) +
      Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) * Math.sin(dLng / 2);
    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
    return EARTH_RADIUS_M * c;
  }

  /**
   * Spherical Shoelace / Excess formula for geodesic polygon area on WGS 84 mean sphere (m^2).
   */
  function sphericalPolygonArea(latlngs) {
    if (!latlngs || latlngs.length < 3) return 0;
    const toRad = (deg) => (deg * Math.PI) / 180;
    let total = 0;
    const n = latlngs.length;
    for (let i = 0; i < n; i++) {
      const p1 = latlngs[i];
      const p2 = latlngs[(i + 1) % n];
      const lon1 = toRad(p1.lng);
      const lat1 = toRad(p1.lat);
      const lon2 = toRad(p2.lng);
      const lat2 = toRad(p2.lat);
      total += (lon2 - lon1) * (2 + Math.sin(lat1) + Math.sin(lat2));
    }
    return Math.abs((total * EARTH_RADIUS_M * EARTH_RADIUS_M) / 2);
  }

  function jenjangTagClass(jenjang) {
    if (jenjang === "SD") return "tag-SD";
    if (jenjang === "SMP") return "tag-SMP";
    return "tag-SMA";
  }

  function createSchoolMarkerIcon(jenjang) {
    const fill = JENJANG_COLORS[jenjang] || "#1d4ed8";
    const svg = `
      <svg xmlns="http://www.w3.org/2000/svg" width="28" height="34" viewBox="0 0 28 34" aria-hidden="true">
        <path d="M14 1C7.37 1 2 6.37 2 13c0 8.5 12 20 12 20s12-11.5 12-20C26 6.37 20.63 1 14 1z" fill="${fill}" stroke="#ffffff" stroke-width="2"/>
        <path d="M14 7.5L8.5 10.5L14 13.5L19.5 10.5L14 7.5Z" fill="#ffffff"/>
        <path d="M10.5 12.4V15.6C10.5 16.5 12.1 17.3 14 17.3C15.9 17.3 17.5 16.5 17.5 15.6V12.4" fill="none" stroke="#ffffff" stroke-width="1.5" stroke-linecap="round"/>
      </svg>`;
    return L.divIcon({
      className: "edu-marker-icon",
      html: svg,
      iconSize: [28, 34],
      iconAnchor: [14, 33],
      popupAnchor: [0, -30],
    });
  }

  // =========================================================================
  // Theme Toggle (Dark Mode / Light Mode with localStorage)
  // =========================================================================
  function initTheme() {
    const saved = localStorage.getItem("edumap-theme") || "light";
    applyTheme(saved);

    document.getElementById("btnThemeToggle").addEventListener("click", () => {
      const current = document.documentElement.getAttribute("data-theme") || "light";
      const next = current === "dark" ? "light" : "dark";
      applyTheme(next);
      localStorage.setItem("edumap-theme", next);
    });
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    const iconSun = document.getElementById("iconSun");
    const iconMoon = document.getElementById("iconMoon");
    if (theme === "dark") {
      iconSun.classList.add("hidden");
      iconMoon.classList.remove("hidden");
    } else {
      iconSun.classList.remove("hidden");
      iconMoon.classList.add("hidden");
    }
    updateChartsTheme();
  }

  function getChartColors() {
    const isDark = document.documentElement.getAttribute("data-theme") === "dark";
    return {
      text: isDark ? "#cbd5e1" : "#334155",
      grid: isDark ? "rgba(148, 163, 184, 0.16)" : "rgba(100, 116, 139, 0.16)",
      primary: isDark ? "#60a5fa" : "#2563eb",
      scatter: isDark ? "rgba(96, 165, 250, 0.85)" : "rgba(37, 99, 235, 0.85)",
      ce90: isDark ? "#34d399" : "#059669",
      tol: isDark ? "#f87171" : "#dc2626",
    };
  }

  function updateChartsTheme() {
    if (state.audit) {
      renderDimensionsChart();
      renderResidualChart();
    }
  }

  // =========================================================================
  // Navigation Tabs & Mobile Drawer
  // =========================================================================
  function initNavigation() {
    const tabBtns = document.querySelectorAll(".nav-tab");
    tabBtns.forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });

    const sidebar = document.getElementById("mapSidebar");
    const backdrop = document.getElementById("drawerBackdrop");
    const openDrawer = () => {
      sidebar.classList.add("open");
      backdrop.classList.add("open");
    };
    const closeDrawer = () => {
      sidebar.classList.remove("open");
      backdrop.classList.remove("open");
    };

    document.getElementById("btnMobileDrawer").addEventListener("click", () => {
      if (sidebar.classList.contains("open")) closeDrawer();
      else openDrawer();
    });
    document.getElementById("btnCloseDrawer").addEventListener("click", closeDrawer);
    backdrop.addEventListener("click", closeDrawer);

    document.getElementById("btnToggleLegend").addEventListener("click", () => {
      document.getElementById("legendBody").classList.toggle("collapsed");
    });

    document.getElementById("btnCloseBanner").addEventListener("click", hideMapBanner);
  }

  function switchTab(tabName) {
    const mapView = document.getElementById("viewMap");
    const auditView = document.getElementById("viewAudit");
    const btnMap = document.getElementById("tabBtnMap");
    const btnAudit = document.getElementById("tabBtnAudit");
    const mobileDrawerBtn = document.getElementById("btnMobileDrawer");

    if (tabName === "map") {
      mapView.classList.add("active");
      mapView.hidden = false;
      auditView.classList.remove("active");
      auditView.hidden = true;
      btnMap.classList.add("active");
      btnMap.setAttribute("aria-selected", "true");
      btnAudit.classList.remove("active");
      btnAudit.setAttribute("aria-selected", "false");
      mobileDrawerBtn.style.visibility = "visible";

      setTimeout(() => {
        if (state.map) state.map.invalidateSize();
      }, 60);
    } else {
      auditView.classList.add("active");
      auditView.hidden = false;
      mapView.classList.remove("active");
      mapView.hidden = true;
      btnAudit.classList.add("active");
      btnAudit.setAttribute("aria-selected", "true");
      btnMap.classList.remove("active");
      btnMap.setAttribute("aria-selected", "false");
      mobileDrawerBtn.style.visibility = "hidden";
      document.getElementById("mapSidebar").classList.remove("open");
      document.getElementById("drawerBackdrop").classList.remove("open");

      setTimeout(() => {
        renderDimensionsChart();
        renderResidualChart();
      }, 60);
    }
  }

  function showMapBanner(message, actionLabel, onAction) {
    const banner = document.getElementById("mapModeBanner");
    const textEl = document.getElementById("mapBannerText");
    const btnAction = document.getElementById("btnBannerAction");

    textEl.textContent = message;
    if (actionLabel && typeof onAction === "function") {
      btnAction.textContent = actionLabel;
      btnAction.classList.remove("hidden");
      btnAction.onclick = onAction;
    } else {
      btnAction.classList.add("hidden");
      btnAction.onclick = null;
    }
    banner.classList.remove("hidden");
  }

  function hideMapBanner() {
    document.getElementById("mapModeBanner").classList.add("hidden");
  }

  // =========================================================================
  // Leaflet Map Setup (3 Basemaps, 4 Overlays, Layer Control)
  // =========================================================================
  function initMap() {
    const map = L.map("map", {
      center: MEDAN_CENTER,
      zoom: MEDAN_ZOOM,
      zoomControl: true,
    });

    const osm = L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution:
        '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> | EduMap Medan',
    });

    const cartoDark = L.tileLayer("https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png", {
      maxZoom: 19,
      subdomains: "abcd",
      attribution:
        '&copy; OpenStreetMap &copy; <a href="https://carto.com/attributions" target="_blank" rel="noopener">CARTO</a> | EduMap Medan',
    });

    const esriSat = L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
      {
        maxZoom: 19,
        attribution:
          'Tiles &copy; Esri &mdash; Source: Esri, Maxar, Earthstar Geographics | EduMap Medan',
      }
    );

    osm.addTo(map);
    state.baseLayers = {
      OpenStreetMap: osm,
      "CARTO Dark Matter": cartoDark,
      "Esri World Imagery": esriSat,
    };

    state.layers.SD = L.layerGroup().addTo(map);
    state.layers.SMP = L.layerGroup().addTo(map);
    state.layers["SMA/SMK"] = L.layerGroup().addTo(map);
    state.layers.errorVectors = L.layerGroup(); // Opsional, aktif dari Layer Control atau tombol Dashboard
    state.layers.tools = L.layerGroup().addTo(map);

    const overlayLayers = {
      "Sekolah Dasar (SD)": state.layers.SD,
      "Sekolah Menengah Pertama (SMP)": state.layers.SMP,
      "SMA / SMK": state.layers["SMA/SMK"],
      "Sampel Uji Akurasi & Vektor Error (50 Titik)": state.layers.errorVectors,
    };

    state.layerControl = L.control.layers(state.baseLayers, overlayLayers, {
      position: "topright",
      collapsed: true,
    }).addTo(map);

    L.control.scale({ imperial: false, position: "bottomright" }).addTo(map);

    map.on("click", handleMapClick);
    map.on("locationfound", handleLocationFound);
    map.on("locationerror", handleLocationError);

    state.map = map;
  }

  // =========================================================================
  // Data Loading (GeoJSON + Audit JSON)
  // =========================================================================
  async function loadAllData() {
    try {
      const [geoResp, auditResp] = await Promise.all([
        fetch("data/sekolah_medan.geojson"),
        fetch("data/audit_kualitas.json"),
      ]);

      if (!geoResp.ok) throw new Error(`Gagal memuat GeoJSON (${geoResp.status})`);
      if (!auditResp.ok) throw new Error(`Gagal memuat Audit JSON (${auditResp.status})`);

      const geoData = await geoResp.json();
      const auditData = await auditResp.json();

      state.schools = (geoData.features || []).map((f) => f.properties);
      state.audit = auditData;

      populateKecamatanFilter();
      applySchoolFilters();
      buildErrorVectorLayer();
      renderAuditDashboard();
    } catch (err) {
      showMapBanner(
        "Gagal memuat berkas data JSON/GeoJSON. Pastikan aplikasi dibuka melalui server HTTP lokal atau GitHub Pages.",
        null,
        null
      );
      console.error("EduMap Medan data load error:", err);
    }
  }

  function populateKecamatanFilter() {
    const select = document.getElementById("filterKecamatan");
    const kecList = Array.from(new Set(state.schools.map((s) => s.kecamatan))).sort();
    select.innerHTML = `<option value="ALL">Semua Kecamatan (${kecList.length})</option>`;
    kecList.forEach((k) => {
      const opt = document.createElement("option");
      opt.value = k;
      opt.textContent = k;
      select.appendChild(opt);
    });
  }

  function buildSchoolPopup(s) {
    return `
      <div class="popup-head">
        <h3 class="popup-title">${escapeHtml(s.nama_sekolah)}</h3>
        <span class="tag-jenjang ${jenjangTagClass(s.jenjang)}">${escapeHtml(s.jenjang)}</span>
      </div>
      <table class="popup-table">
        <tr><td>ID Fitur</td><td class="mono">${escapeHtml(s.id)}</td></tr>
        <tr><td>Status</td><td>${escapeHtml(s.status)}</td></tr>
        <tr><td>Kecamatan</td><td>${escapeHtml(s.kecamatan)}</td></tr>
        <tr><td>Alamat</td><td>${escapeHtml(s.alamat)}</td></tr>
        <tr><td>Koordinat</td><td class="mono">${formatNum(s.lat, 6)}, ${formatNum(s.lng, 6)}</td></tr>
        <tr><td>Sumber</td><td>${escapeHtml(s.sumber)}</td></tr>
      </table>
    `;
  }

  function applySchoolFilters() {
    const q = document.getElementById("searchSchool").value.trim().toLowerCase();
    const jenjang = document.getElementById("filterJenjang").value;
    const status = document.getElementById("filterStatus").value;
    const kec = document.getElementById("filterKecamatan").value;

    const filtered = state.schools.filter((s) => {
      if (jenjang !== "ALL" && s.jenjang !== jenjang) return false;
      if (status !== "ALL" && s.status !== status) return false;
      if (kec !== "ALL" && s.kecamatan !== kec) return false;
      if (q) {
        const hay = `${s.nama_sekolah} ${s.kecamatan} ${s.alamat} ${s.id}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    state.filteredSchools = filtered;
    renderSchoolMarkers(filtered);
    renderSchoolList(filtered);
    updateSummaryCounters(filtered);
  }

  function renderSchoolMarkers(schools) {
    state.layers.SD.clearLayers();
    state.layers.SMP.clearLayers();
    state.layers["SMA/SMK"].clearLayers();
    state.markersById.clear();

    schools.forEach((s) => {
      const marker = L.marker([s.lat, s.lng], {
        icon: createSchoolMarkerIcon(s.jenjang),
      });
      marker.bindTooltip(`${s.nama_sekolah} (${s.jenjang})`, {
        direction: "top",
        offset: [0, -28],
      });
      marker.bindPopup(buildSchoolPopup(s), { maxWidth: 300 });

      const targetGroup = state.layers[s.jenjang] || state.layers.SD;
      marker.addTo(targetGroup);
      state.markersById.set(s.id, { marker, data: s });
    });
  }

  function renderSchoolList(schools) {
    const listEl = document.getElementById("schoolList");
    const countBadge = document.getElementById("listCountBadge");
    countBadge.textContent = `${schools.length} ditampilkan`;

    if (schools.length === 0) {
      listEl.innerHTML = `<li class="school-item"><div class="school-item-meta">Tidak ada fasilitas pendidikan yang sesuai kriteria pencarian.</div></li>`;
      return;
    }

    const frag = document.createDocumentFragment();
    schools.forEach((s) => {
      const li = document.createElement("li");
      li.className = "school-item";
      li.innerHTML = `
        <div class="school-item-top">
          <span class="school-item-name" title="${escapeHtml(s.nama_sekolah)}">${escapeHtml(s.nama_sekolah)}</span>
          <span class="tag-jenjang ${jenjangTagClass(s.jenjang)}">${escapeHtml(s.jenjang)}</span>
        </div>
        <div class="school-item-meta">${escapeHtml(s.status)} &middot; ${escapeHtml(s.kecamatan)}</div>
      `;
      li.addEventListener("click", () => {
        focusSchoolOnMap(s.id);
        document.getElementById("mapSidebar").classList.remove("open");
        document.getElementById("drawerBackdrop").classList.remove("open");
      });
      frag.appendChild(li);
    });

    listEl.innerHTML = "";
    listEl.appendChild(frag);
  }

  function updateSummaryCounters(schools) {
    const total = schools.length;
    const sd = schools.filter((s) => s.jenjang === "SD").length;
    const smp = schools.filter((s) => s.jenjang === "SMP").length;
    const sma = schools.filter((s) => s.jenjang === "SMA/SMK").length;

    document.getElementById("countTotal").textContent = total;
    document.getElementById("countSD").textContent = sd;
    document.getElementById("countSMP").textContent = smp;
    document.getElementById("countSMA").textContent = sma;
  }

  function focusSchoolOnMap(schoolId) {
    const entry = state.markersById.get(schoolId);
    if (!entry) return;
    const targetGroup = state.layers[entry.data.jenjang];
    if (targetGroup && !state.map.hasLayer(targetGroup)) {
      state.map.addLayer(targetGroup);
    }
    state.map.setView([entry.data.lat, entry.data.lng], 16, { animate: true });
    entry.marker.openPopup();
  }

  // =========================================================================
  // Error Vector Layer (50 Stratified Test Points from audit_kualitas.json)
  // =========================================================================
  function buildErrorVectorLayer() {
    if (!state.audit) return;
    const group = state.layers.errorVectors;
    group.clearLayers();
    state.errorMarkersById.clear();

    const points = state.audit.akurasi_posisi.titik_uji || [];
    points.forEach((pt) => {
      // Hitung titik ujung vektor terpembesar (80x) agar arah & besaran error terlihat jelas di peta
      const dLat = pt.lat_obs - pt.lat_ref;
      const dLng = pt.lng_obs - pt.lng_ref;
      const magRefLat = pt.lat_obs - dLat * VECTOR_EXAGGERATION;
      const magRefLng = pt.lng_obs - dLng * VECTOR_EXAGGERATION;

      // Garis vektor pergeseran
      L.polyline(
        [
          [pt.lat_obs, pt.lng_obs],
          [magRefLat, magRefLng],
        ],
        {
          color: "#dc2626",
          weight: 2.2,
          dashArray: "4, 4",
          opacity: 0.9,
        }
      ).addTo(group);

      // Titik Ground Truth (ujung vektor terpembesar)
      L.circleMarker([magRefLat, magRefLng], {
        radius: 4.5,
        color: "#ffffff",
        weight: 1.5,
        fillColor: "#059669",
        fillOpacity: 0.95,
      })
        .bindTooltip(`Ground Truth (80x): ${pt.nama_sekolah}`, { direction: "top" })
        .addTo(group);

      // Titik Observasi
      const obsMarker = L.circleMarker([pt.lat_obs, pt.lng_obs], {
        radius: 6,
        color: "#ffffff",
        weight: 2,
        fillColor: "#dc2626",
        fillOpacity: 0.95,
      });

      const popupHtml = `
        <div class="popup-head">
          <h3 class="popup-title">Titik Uji #${pt.no} — ${escapeHtml(pt.nama_sekolah)}</h3>
          <span class="tag-jenjang ${jenjangTagClass(pt.jenjang)}">${escapeHtml(pt.jenjang)}</span>
        </div>
        <table class="popup-table">
          <tr><td>X / Y Obs</td><td class="mono">${formatNum(pt.x_obs, 2)}, ${formatNum(pt.y_obs, 2)}</td></tr>
          <tr><td>X / Y Ref</td><td class="mono">${formatNum(pt.x_ref, 2)}, ${formatNum(pt.y_ref, 2)}</td></tr>
          <tr><td>dx / dy</td><td class="mono">${pt.dx >= 0 ? "+" : ""}${formatNum(pt.dx, 3)} m, ${pt.dy >= 0 ? "+" : ""}${formatNum(pt.dy, 3)} m</td></tr>
          <tr><td>Error 2D</td><td class="mono"><strong>${formatNum(pt.error_2d, 3)} m</strong> (Toleransi &le; 2,5 m)</td></tr>
          <tr><td>Visualisasi</td><td>Garis vektor diperbesar ${VECTOR_EXAGGERATION}x dari skala sebenarnya</td></tr>
        </table>
      `;
      obsMarker.bindTooltip(`Uji #${pt.no}: ${pt.nama_sekolah} (Error ${formatNum(pt.error_2d, 3)} m)`, {
        direction: "top",
      });
      obsMarker.bindPopup(popupHtml, { maxWidth: 320 });
      obsMarker.addTo(group);

      state.errorMarkersById.set(pt.id_sekolah, { marker: obsMarker, pt });
    });
  }

  function showErrorDistributionOnMap(specificSchoolId = null) {
    switchTab("map");

    if (!state.map.hasLayer(state.layers.errorVectors)) {
      state.map.addLayer(state.layers.errorVectors);
    }

    if (specificSchoolId && state.errorMarkersById.has(specificSchoolId)) {
      const { marker, pt } = state.errorMarkersById.get(specificSchoolId);
      state.map.setView([pt.lat_obs, pt.lng_obs], 16, { animate: true });
      setTimeout(() => marker.openPopup(), 250);
    } else if (state.audit) {
      const latlngs = state.audit.akurasi_posisi.titik_uji.map((p) => [p.lat_obs, p.lng_obs]);
      if (latlngs.length > 0) {
        state.map.fitBounds(L.latLngBounds(latlngs), { padding: [36, 36] });
      }
    }

    showMapBanner(
      `Layer 50 Titik Sampel Uji Akurasi aktif (RMSE_2D = ${formatNum(
        state.audit.akurasi_posisi.rmse_2d,
        3
      )} m, CE90 = ${formatNum(
        state.audit.akurasi_posisi.ce90,
        3
      )} m). Vektor error diperbesar ${VECTOR_EXAGGERATION}x agar mudah diamati.`,
      "Sembunyikan Layer Error",
      () => {
        if (state.map.hasLayer(state.layers.errorVectors)) {
          state.map.removeLayer(state.layers.errorVectors);
        }
        hideMapBanner();
      }
    );
  }

  // =========================================================================
  // Spatial Interaction Tools: Geolocation + 3 Nearest, Distance, Area
  // =========================================================================
  function initFilterAndToolControls() {
    document.getElementById("searchSchool").addEventListener("input", applySchoolFilters);
    document.getElementById("filterJenjang").addEventListener("change", applySchoolFilters);
    document.getElementById("filterStatus").addEventListener("change", applySchoolFilters);
    document.getElementById("filterKecamatan").addEventListener("change", applySchoolFilters);

    document.getElementById("btnResetFilter").addEventListener("click", () => {
      document.getElementById("searchSchool").value = "";
      document.getElementById("filterJenjang").value = "ALL";
      document.getElementById("filterStatus").value = "ALL";
      document.getElementById("filterKecamatan").value = "ALL";
      applySchoolFilters();
    });

    document.getElementById("btnFitMedan").addEventListener("click", () => {
      state.map.setView(MEDAN_CENTER, MEDAN_ZOOM, { animate: true });
    });

    document.getElementById("btnToolLocate").addEventListener("click", startGeolocationTool);
    document.getElementById("btnToolDistance").addEventListener("click", () => toggleMeasureTool("distance"));
    document.getElementById("btnToolArea").addEventListener("click", () => toggleMeasureTool("area"));
    document.getElementById("btnClearTools").addEventListener("click", clearSpatialTools);
  }

  function setToolButtonsState(activeTool) {
    document.getElementById("btnToolLocate").classList.toggle("active", activeTool === "locate");
    document.getElementById("btnToolDistance").classList.toggle("active", activeTool === "distance");
    document.getElementById("btnToolArea").classList.toggle("active", activeTool === "area");
    document.getElementById("btnClearTools").classList.toggle("hidden", !activeTool);
  }

  function clearSpatialTools() {
    state.activeTool = null;
    state.measurePoints = [];
    state.layers.tools.clearLayers();
    setToolButtonsState(null);
    const out = document.getElementById("toolOutput");
    out.classList.add("hidden");
    out.innerHTML = "";
    state.map.getContainer().style.cursor = "";
    hideMapBanner();
  }

  function startGeolocationTool() {
    clearSpatialTools();
    state.activeTool = "locate";
    setToolButtonsState("locate");

    const out = document.getElementById("toolOutput");
    out.classList.remove("hidden");
    out.innerHTML = `<div class="tool-output-title">Mendeteksi Lokasi Anda...</div><div>Mohon izinkan akses lokasi pada browser.</div>`;

    state.map.locate({
      setView: true,
      maxZoom: 14,
      enableHighAccuracy: true,
      timeout: 10000,
    });
  }

  function handleLocationFound(e) {
    if (state.activeTool !== "locate") return;
    renderNearestSchoolsFromPoint(e.latlng.lat, e.latlng.lng, e.accuracy || 60, "Lokasi Perangkat Anda");
  }

  function handleLocationError() {
    if (state.activeTool !== "locate") return;
    const out = document.getElementById("toolOutput");
    out.classList.remove("hidden");
    out.innerHTML = `
      <div class="tool-output-title">Akses Lokasi Tidak Tersedia</div>
      <div style="margin-bottom:8px;">Browser memblokir atau tidak menemukan GPS. Anda dapat menguji fitur Haversine 3 sekolah terdekat dari titik acuan Kampus USU Medan.</div>
      <button id="btnFallbackUSU" type="button" class="btn-outline btn-xs">Gunakan Titik Uji Kampus USU</button>
    `;
    document.getElementById("btnFallbackUSU").addEventListener("click", () => {
      renderNearestSchoolsFromPoint(3.5658, 98.6565, 85, "Titik Uji Kampus USU Medan");
    });
  }

  function renderNearestSchoolsFromPoint(lat, lng, accuracyMeters, label) {
    state.layers.tools.clearLayers();

    // Lingkaran akurasi + titik pengguna
    L.circle([lat, lng], {
      radius: Math.min(Math.max(accuracyMeters, 30), 600),
      color: "#1d4ed8",
      fillColor: "#3b82f6",
      fillOpacity: 0.14,
      weight: 1.5,
    }).addTo(state.layers.tools);

    L.circleMarker([lat, lng], {
      radius: 7,
      color: "#ffffff",
      weight: 2.5,
      fillColor: "#1d4ed8",
      fillOpacity: 1,
    })
      .bindPopup(`<strong>${escapeHtml(label)}</strong><br/><span class="mono">${formatNum(lat, 6)}, ${formatNum(lng, 6)}</span>`)
      .addTo(state.layers.tools)
      .openPopup();

    // Hitung 3 sekolah terdekat menggunakan formula Haversine
    const ranked = state.schools
      .map((s) => ({
        school: s,
        dist: haversineDistance(lat, lng, s.lat, s.lng),
      }))
      .sort((a, b) => a.dist - b.dist)
      .slice(0, 3);

    const bounds = L.latLngBounds([[lat, lng]]);
    ranked.forEach((item, idx) => {
      bounds.extend([item.school.lat, item.school.lng]);
      L.polyline(
        [
          [lat, lng],
          [item.school.lat, item.school.lng],
        ],
        {
          color: "#1d4ed8",
          weight: 2,
          dashArray: "6, 5",
          opacity: 0.85,
        }
      )
        .bindTooltip(`#${idx + 1} Terdekat: ${item.school.nama_sekolah} (${formatDistance(item.dist)})`)
        .addTo(state.layers.tools);
    });

    state.map.fitBounds(bounds, { padding: [50, 50] });

    const out = document.getElementById("toolOutput");
    out.classList.remove("hidden");
    out.innerHTML = `
      <div class="tool-output-title">3 Sekolah Terdekat (Haversine)</div>
      <div style="font-size:11px; color:var(--text-muted); margin-bottom:4px;">Acuan: ${escapeHtml(label)}</div>
      <ul class="nearest-list">
        ${ranked
          .map(
            (r, i) => `
          <li class="nearest-item" data-school-id="${escapeHtml(r.school.id)}">
            <span class="nearest-name">${i + 1}. ${escapeHtml(r.school.nama_sekolah)}</span>
            <span class="nearest-dist">${r.dist >= 1000 ? (r.dist / 1000).toFixed(2) + " km" : Math.round(r.dist) + " m"}</span>
          </li>`
          )
          .join("")}
      </ul>
    `;

    out.querySelectorAll(".nearest-item").forEach((el) => {
      el.addEventListener("click", () => focusSchoolOnMap(el.dataset.schoolId));
    });
  }

  function toggleMeasureTool(mode) {
    if (state.activeTool === mode) {
      clearSpatialTools();
      return;
    }
    clearSpatialTools();
    state.activeTool = mode;
    setToolButtonsState(mode);
    state.map.getContainer().style.cursor = "crosshair";

    const out = document.getElementById("toolOutput");
    out.classList.remove("hidden");
    if (mode === "distance") {
      out.innerHTML = `<div class="tool-output-title">Mode Ukur Jarak Aktif</div><div>Klik berurutan pada peta untuk mengukur panjang segmen (Haversine).</div>`;
      showMapBanner("Mode Ukur Jarak aktif: klik beberapa titik pada peta untuk mengukur jarak.", "Selesai", clearSpatialTools);
    } else {
      out.innerHTML = `<div class="tool-output-title">Mode Ukur Luas Aktif</div><div>Klik minimal 3 titik pada peta untuk membentuk poligon (Spherical Shoelace).</div>`;
      showMapBanner("Mode Ukur Luas aktif: klik minimal 3 titik pada peta untuk menghitung luas area.", "Selesai", clearSpatialTools);
    }
  }

  function handleMapClick(e) {
    if (state.activeTool !== "distance" && state.activeTool !== "area") return;
    state.measurePoints.push(e.latlng);
    redrawMeasurement();
  }

  function redrawMeasurement() {
    state.layers.tools.clearLayers();
    const pts = state.measurePoints;
    const out = document.getElementById("toolOutput");
    out.classList.remove("hidden");

    pts.forEach((pt, idx) => {
      L.circleMarker(pt, {
        radius: 5,
        color: "#ffffff",
        weight: 2,
        fillColor: state.activeTool === "distance" ? "#2563eb" : "#7c3aed",
        fillOpacity: 1,
      })
        .bindTooltip(`Titik ${idx + 1}`)
        .addTo(state.layers.tools);
    });

    if (state.activeTool === "distance") {
      let totalMeters = 0;
      if (pts.length >= 2) {
        L.polyline(pts, {
          color: "#2563eb",
          weight: 3,
          dashArray: "7, 6",
        }).addTo(state.layers.tools);

        for (let i = 1; i < pts.length; i++) {
          totalMeters += haversineDistance(pts[i - 1].lat, pts[i - 1].lng, pts[i].lat, pts[i].lng);
        }
      }
      out.innerHTML = `
        <div class="tool-output-title">Pengukuran Jarak (${pts.length} titik)</div>
        <div class="tool-metric-big">${formatDistance(totalMeters)}</div>
        <div style="display:flex; gap:6px; margin-top:6px;">
          <button id="btnUndoMeasure" type="button" class="btn-ghost btn-xs">Urungkan Titik</button>
          <button id="btnResetMeasure" type="button" class="btn-ghost btn-xs">Hapus</button>
        </div>
      `;
    } else if (state.activeTool === "area") {
      let areaM2 = 0;
      let perimM = 0;
      if (pts.length >= 2) {
        for (let i = 1; i < pts.length; i++) {
          perimM += haversineDistance(pts[i - 1].lat, pts[i - 1].lng, pts[i].lat, pts[i].lng);
        }
      }
      if (pts.length >= 3) {
        perimM += haversineDistance(pts[pts.length - 1].lat, pts[pts.length - 1].lng, pts[0].lat, pts[0].lng);
        areaM2 = sphericalPolygonArea(pts);
        L.polygon(pts, {
          color: "#7c3aed",
          weight: 2.5,
          dashArray: "5, 4",
          fillColor: "#7c3aed",
          fillOpacity: 0.18,
        }).addTo(state.layers.tools);
      } else if (pts.length === 2) {
        L.polyline(pts, { color: "#7c3aed", weight: 2.5, dashArray: "5, 4" }).addTo(state.layers.tools);
      }

      out.innerHTML = `
        <div class="tool-output-title">Pengukuran Luas (${pts.length} titik)</div>
        <div class="tool-metric-big">${pts.length >= 3 ? formatArea(areaM2) : "Tambah titik lagi (min. 3)"}</div>
        <div style="font-size:11.5px; color:var(--text-muted);">Keliling: ${formatDistance(perimM)}</div>
        <div style="display:flex; gap:6px; margin-top:6px;">
          <button id="btnUndoMeasure" type="button" class="btn-ghost btn-xs">Urungkan Titik</button>
          <button id="btnResetMeasure" type="button" class="btn-ghost btn-xs">Hapus</button>
        </div>
      `;
    }

    const undoBtn = document.getElementById("btnUndoMeasure");
    const resetBtn = document.getElementById("btnResetMeasure");
    if (undoBtn) {
      undoBtn.addEventListener("click", () => {
        state.measurePoints.pop();
        redrawMeasurement();
      });
    }
    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        state.measurePoints = [];
        redrawMeasurement();
      });
    }
  }

  // =========================================================================
  // Audit Quality Dashboard (Proyek Tahap 2)
  // =========================================================================
  function renderAuditDashboard() {
    const a = state.audit;
    if (!a) return;

    const pos = a.akurasi_posisi;
    const cls = a.akurasi_klasifikasi;
    const kt = a.kelengkapan_dan_topologi;
    const ov = a.skor_audit_keseluruhan;

    // Hero & Top KPI Strip
    document.getElementById("heroWeightedScore").textContent = formatNum(ov.skor_berbobot, 2);
    const heroBadge = document.getElementById("heroVerdictBadge");
    heroBadge.textContent = ov.status_rekomendasi;
    heroBadge.className = `status-badge ${ov.skor_berbobot >= 90 ? "status-pass" : "status-warn"}`;

    document.getElementById("metricRmse2d").textContent = `${formatNum(pos.rmse_2d, 3)} m`;
    document.getElementById("metricCe90").textContent = `${formatNum(pos.ce90, 3)} m`;
    document.getElementById("metricOa").textContent = `${formatNum(cls.overall_accuracy_pct, 2)}%`;
    document.getElementById("metricKappa").textContent = formatNum(cls.cohens_kappa, 4);
    document.getElementById("metricLandis").textContent = `Landis & Koch: ${cls.kategori_landis_koch}`;
    document.getElementById("metricCompleteness").textContent = `${formatNum(kt.completeness_ratio_pct, 1)}%`;

    // Positional Sub-Metrics
    document.getElementById("valRmseX").textContent = `${formatNum(pos.rmse_x, 3)} m`;
    document.getElementById("valRmseY").textContent = `${formatNum(pos.rmse_y, 3)} m`;
    document.getElementById("valMeanDx").textContent = `${pos.mean_dx >= 0 ? "+" : ""}${formatNum(pos.mean_dx, 3)} m`;
    document.getElementById("valMeanDy").textContent = `${pos.mean_dy >= 0 ? "+" : ""}${formatNum(pos.mean_dy, 3)} m`;
    document.getElementById("valBiasRatioX").textContent = formatNum(pos.ratio_bias_x, 3);
    document.getElementById("valBiasRatioY").textContent = formatNum(pos.ratio_bias_y, 3);
    document.getElementById("valBiasRatio2d").textContent = formatNum(pos.ratio_bias_2d, 3);
    document.getElementById("valMinErr").textContent = `${formatNum(pos.min_error_2d, 3)} m`;
    document.getElementById("valMaxErr").textContent = `${formatNum(pos.max_error_2d, 3)} m`;
    document.getElementById("textBiasDiagnosis").textContent = pos.diagnosis_pola_error;

    // 7 Dimensions Simulator
    state.simDimensions = a.dimensi_kualitas.map((d) => ({ ...d }));
    renderDimensionsSliders();
    updateDimensionSimulation();

    // 50-Point Table
    renderTestPointsTable();
    document.getElementById("searchTestPoints").addEventListener("input", renderTestPointsTable);
    document.getElementById("filterTestJenjang").addEventListener("change", renderTestPointsTable);

    // Interactive Confusion Matrix
    state.cmMatrix = cls.matriks_konfusi.map((row) => [...row]);
    renderConfusionMatrix();

    // Completeness, Topology & SDG Cards
    renderTopologyAndSdg();

    // CTA Buttons
    document.getElementById("btnShowErrorsOnMap").addEventListener("click", () => showErrorDistributionOnMap());
    document.getElementById("btnResetDimensions").addEventListener("click", () => {
      state.simDimensions = state.audit.dimensi_kualitas.map((d) => ({ ...d }));
      renderDimensionsSliders();
      updateDimensionSimulation();
    });
    document.getElementById("btnResetMatrix").addEventListener("click", () => {
      state.cmMatrix = state.audit.akurasi_klasifikasi.matriks_konfusi.map((row) => [...row]);
      renderConfusionMatrix();
    });
  }

  function renderDimensionsSliders() {
    const container = document.getElementById("dimensionsList");
    container.innerHTML = "";
    state.simDimensions.forEach((dim, idx) => {
      const div = document.createElement("div");
      div.className = "dim-card";
      div.innerHTML = `
        <div class="dim-top">
          <div class="dim-name">${escapeHtml(dim.nama)} <span class="dim-term">(${escapeHtml(dim.istilah)})</span></div>
          <div class="dim-nums">
            <span class="dim-weight">Bobot ${dim.bobot}%</span>
            <span class="dim-score-val" id="dimVal-${idx}">${formatNum(dim.skor, 1)}</span>
          </div>
        </div>
        <input type="range" class="dim-slider" min="0" max="100" step="0.5" value="${dim.skor}" data-idx="${idx}" aria-label="Skor dimensi ${escapeHtml(dim.nama)}" />
        <p class="dim-desc">${escapeHtml(dim.ringkasan)}</p>
      `;
      div.querySelector("input").addEventListener("input", (e) => {
        const val = parseFloat(e.target.value);
        state.simDimensions[idx].skor = val;
        document.getElementById(`dimVal-${idx}`).textContent = formatNum(val, 1);
        updateDimensionSimulation();
      });
      container.appendChild(div);
    });
  }

  function updateDimensionSimulation() {
    const totalScore = state.simDimensions.reduce((acc, d) => acc + (d.bobot * d.skor) / 100, 0);
    document.getElementById("simFinalScore").textContent = `${formatNum(totalScore, 2)} / 100`;

    const badge = document.getElementById("simStatusBadge");
    const note = document.getElementById("simStatusNote");

    if (totalScore >= 90) {
      badge.textContent = "LAYAK OPERASIONAL PENUH";
      badge.className = "status-pill status-pass";
      note.textContent = "Dataset memenuhi seluruh ambang standar pemetaan skala 1:5.000 dan siap dipublikasikan sebagai layanan informasi geospasial.";
    } else if (totalScore >= 80) {
      badge.textContent = "LAYAK DENGAN CATATAN MINOR";
      badge.className = "status-pill status-warn";
      note.textContent = "Dataset dapat digunakan untuk analisis indikatif, namun disarankan melakukan verifikasi ulang pada dimensi yang nilainya turun.";
    } else if (totalScore >= 70) {
      badge.textContent = "PERLU PERBAIKAN TERARAH";
      badge.className = "status-pill status-warn";
      note.textContent = "Diperlukan pembersihan atribut dan kalibrasi koordinat sebelum digunakan sebagai rujukan kebijakan.";
    } else {
      badge.textContent = "TIDAK LAYAK / AKUISISI ULANG";
      badge.className = "status-pill status-fail";
      note.textContent = "Kualitas data di bawah ambang minimum; lakukan survei ulang dan validasi lapangan menyeluruh.";
    }

    renderDimensionsChart();
  }

  function renderDimensionsChart() {
    const canvas = document.getElementById("chartDimensions");
    if (!canvas || typeof Chart === "undefined" || !state.simDimensions.length) return;
    const colors = getChartColors();

    if (state.charts.dimensions) {
      state.charts.dimensions.destroy();
    }

    state.charts.dimensions = new Chart(canvas.getContext("2d"), {
      type: "bar",
      data: {
        labels: state.simDimensions.map((d) => d.nama),
        datasets: [
          {
            label: "Skor Dimensi (0-100)",
            data: state.simDimensions.map((d) => d.skor),
            backgroundColor: colors.primary,
            borderRadius: 5,
            barThickness: 18,
          },
        ],
      },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (ctx) => {
                const dim = state.simDimensions[ctx.dataIndex];
                const contrib = ((dim.bobot * dim.skor) / 100).toFixed(2);
                return `Skor: ${dim.skor.toFixed(1)} | Kontribusi: ${contrib} poin`;
              },
            },
          },
        },
        scales: {
          x: {
            min: 0,
            max: 100,
            ticks: { color: colors.text, font: { size: 11 } },
            grid: { color: colors.grid },
          },
          y: {
            ticks: { color: colors.text, font: { size: 11, weight: "600" } },
            grid: { display: false },
          },
        },
      },
    });
  }

  function makeCircleDataset(radius, steps = 72) {
    const pts = [];
    for (let i = 0; i <= steps; i++) {
      const angle = (i / steps) * 2 * Math.PI;
      pts.push({
        x: Number((radius * Math.cos(angle)).toFixed(3)),
        y: Number((radius * Math.sin(angle)).toFixed(3)),
      });
    }
    return pts;
  }

  function renderResidualChart() {
    const canvas = document.getElementById("chartResidual");
    if (!canvas || typeof Chart === "undefined" || !state.audit) return;

    const colors = getChartColors();
    const pos = state.audit.akurasi_posisi;
    const pts = pos.titik_uji.map((p) => ({
      x: p.dx,
      y: p.dy,
      label: `#${p.no} ${p.nama_sekolah}`,
      err: p.error_2d,
    }));

    if (state.charts.residual) {
      state.charts.residual.destroy();
    }

    state.charts.residual = new Chart(canvas.getContext("2d"), {
      type: "scatter",
      data: {
        datasets: [
          {
            label: "Residual 50 Titik Uji (dx, dy)",
            data: pts,
            backgroundColor: colors.scatter,
            borderColor: "#ffffff",
            borderWidth: 1,
            pointRadius: 5,
            pointHoverRadius: 7,
          },
          {
            label: `Batas CE90 (${formatNum(pos.ce90, 2)} m)`,
            data: makeCircleDataset(pos.ce90),
            showLine: true,
            fill: false,
            borderColor: colors.ce90,
            borderWidth: 2,
            borderDash: [5, 4],
            pointRadius: 0,
            tension: 0,
          },
          {
            label: `Toleransi Skala 1:5.000 (${formatNum(pos.ambang_toleransi_m, 1)} m)`,
            data: makeCircleDataset(pos.ambang_toleransi_m),
            showLine: true,
            fill: false,
            borderColor: colors.tol,
            borderWidth: 2,
            pointRadius: 0,
            tension: 0,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: "bottom",
            labels: {
              color: colors.text,
              usePointStyle: true,
              boxWidth: 8,
              font: { size: 11 },
            },
          },
          tooltip: {
            callbacks: {
              label: (ctx) => {
                const raw = ctx.raw;
                if (raw && raw.label) {
                  return `${raw.label}: dx=${raw.x.toFixed(3)} m, dy=${raw.y.toFixed(3)} m (2D=${raw.err.toFixed(3)} m)`;
                }
                return ctx.dataset.label;
              },
            },
          },
        },
        scales: {
          x: {
            min: -2.8,
            max: 2.8,
            title: { display: true, text: "dx = X_obs - X_ref (meter)", color: colors.text, font: { size: 11, weight: "600" } },
            ticks: { color: colors.text, font: { size: 11 } },
            grid: { color: colors.grid },
          },
          y: {
            min: -2.8,
            max: 2.8,
            title: { display: true, text: "dy = Y_obs - Y_ref (meter)", color: colors.text, font: { size: 11, weight: "600" } },
            ticks: { color: colors.text, font: { size: 11 } },
            grid: { color: colors.grid },
          },
        },
      },
    });
  }

  function renderTestPointsTable() {
    if (!state.audit) return;
    const q = (document.getElementById("searchTestPoints").value || "").trim().toLowerCase();
    const jen = document.getElementById("filterTestJenjang").value;

    const rows = state.audit.akurasi_posisi.titik_uji.filter((pt) => {
      if (jen !== "ALL" && pt.jenjang !== jen) return false;
      if (q) {
        const hay = `${pt.nama_sekolah} ${pt.kecamatan} ${pt.id_sekolah}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    const tbody = document.getElementById("tbodyTestPoints");
    tbody.innerHTML = rows
      .map(
        (pt) => `
      <tr>
        <td class="mono">${pt.no}</td>
        <td class="mono">${escapeHtml(pt.id_sekolah)}</td>
        <td>${escapeHtml(pt.nama_sekolah)}</td>
        <td><span class="tag-jenjang ${jenjangTagClass(pt.jenjang)}">${escapeHtml(pt.jenjang)}</span></td>
        <td class="mono">${formatNum(pt.x_obs, 3)}</td>
        <td class="mono">${formatNum(pt.y_obs, 3)}</td>
        <td class="mono">${formatNum(pt.x_ref, 3)}</td>
        <td class="mono">${formatNum(pt.y_ref, 3)}</td>
        <td class="mono">${pt.dx >= 0 ? "+" : ""}${formatNum(pt.dx, 3)}</td>
        <td class="mono">${pt.dy >= 0 ? "+" : ""}${formatNum(pt.dy, 3)}</td>
        <td class="mono"><strong>${formatNum(pt.error_2d, 3)}</strong></td>
        <td><button type="button" class="btn-table-focus" data-id="${escapeHtml(pt.id_sekolah)}">Lihat</button></td>
      </tr>`
      )
      .join("");

    tbody.querySelectorAll(".btn-table-focus").forEach((btn) => {
      btn.addEventListener("click", () => showErrorDistributionOnMap(btn.dataset.id));
    });
  }

  // =========================================================================
  // Interactive 3x3 Confusion Matrix + Cohen's Kappa & Landis-Koch
  // =========================================================================
  function getLandisKochBand(kappa) {
    if (kappa > 0.80) return "Almost Perfect";
    if (kappa > 0.60) return "Substantial";
    if (kappa > 0.40) return "Moderate";
    if (kappa > 0.20) return "Fair";
    if (kappa >= 0.0) return "Slight";
    return "Poor";
  }

  function renderConfusionMatrix() {
    const classes = ["SD", "SMP", "SMA/SMK"];
    const m = state.cmMatrix;

    const rowTotals = m.map((r) => r.reduce((s, v) => s + v, 0));
    const colTotals = [0, 1, 2].map((c) => m[0][c] + m[1][c] + m[2][c]);
    const totalN = rowTotals.reduce((s, v) => s + v, 0);
    const diag = m[0][0] + m[1][1] + m[2][2];

    const po = totalN > 0 ? diag / totalN : 0;
    const pe =
      totalN > 0
        ? (rowTotals[0] * colTotals[0] + rowTotals[1] * colTotals[1] + rowTotals[2] * colTotals[2]) /
          (totalN * totalN)
        : 0;
    const kappa = 1 - pe > 0 ? (po - pe) / (1 - pe) : 0;

    const tbody = document.getElementById("confusionMatrixBody");
    tbody.innerHTML = classes
      .map((clsName, r) => {
        const ua = rowTotals[r] > 0 ? (m[r][r] / rowTotals[r]) * 100 : 0;
        return `
          <tr>
            <td class="row-head">${clsName}</td>
            ${[0, 1, 2]
              .map(
                (c) => `
              <td class="${r === c ? "diag-cell" : ""}">
                <input type="number" min="0" max="999" class="cm-input" data-r="${r}" data-c="${c}" value="${m[r][c]}" aria-label="Prediksi ${clsName} Referensi ${classes[c]}" />
              </td>`
              )
              .join("")}
            <td class="mono"><strong>${rowTotals[r]}</strong></td>
            <td class="mono"><strong>${formatNum(ua, 2)}%</strong></td>
          </tr>
        `;
      })
      .join("");

    const tfoot = document.getElementById("confusionMatrixFoot");
    tfoot.innerHTML = `
      <tr>
        <td class="row-head">Total Kolom</td>
        ${colTotals.map((ct) => `<td class="mono"><strong>${ct}</strong></td>`).join("")}
        <td class="mono"><strong>${totalN}</strong></td>
        <td class="mono">&mdash;</td>
      </tr>
      <tr>
        <td class="row-head">Producer's Acc (PA)</td>
        ${[0, 1, 2]
          .map((c) => {
            const pa = colTotals[c] > 0 ? (m[c][c] / colTotals[c]) * 100 : 0;
            return `<td class="mono"><strong>${formatNum(pa, 2)}%</strong></td>`;
          })
          .join("")}
        <td class="mono" colspan="2"><strong>OA = ${formatNum(po * 100, 2)}%</strong></td>
      </tr>
    `;

    tbody.querySelectorAll(".cm-input").forEach((inp) => {
      inp.addEventListener("change", (e) => {
        const r = Number(e.target.dataset.r);
        const c = Number(e.target.dataset.c);
        const val = Math.max(0, parseInt(e.target.value, 10) || 0);
        state.cmMatrix[r][c] = val;
        renderConfusionMatrix();
      });
    });

    // Update Kappa Panel
    const oaPct = po * 100;
    const band = getLandisKochBand(kappa);
    document.getElementById("cmTotalN").textContent = totalN;
    document.getElementById("cmPo").textContent = `${formatNum(oaPct, 2)}%`;
    document.getElementById("cmPe").textContent = formatNum(pe, 4);
    document.getElementById("cmKappa").textContent = formatNum(kappa, 4);
    document.getElementById("cmLandisLabel").textContent = band;

    document.querySelectorAll("#landisScale .landis-seg").forEach((seg) => {
      seg.classList.toggle("active", seg.dataset.band === band);
    });

    const passOa = document.getElementById("cmPassOa");
    if (oaPct >= 85) {
      passOa.textContent = "OA >= 85% LULUS";
      passOa.className = "status-pill status-pass";
    } else {
      passOa.textContent = "OA < 85% TIDAK LULUS";
      passOa.className = "status-pill status-fail";
    }

    const passKappa = document.getElementById("cmPassKappa");
    if (kappa >= 0.80) {
      passKappa.textContent = "Kappa >= 0.80 LULUS";
      passKappa.className = "status-pill status-pass";
    } else {
      passKappa.textContent = "Kappa < 0.80 PERLU PERBAIKAN";
      passKappa.className = "status-pill status-fail";
    }
  }

  function renderTopologyAndSdg() {
    const kt = state.audit.kelengkapan_dan_topologi;
    const sdg = state.audit.identitas.sdg;

    const topoItems = [
      {
        label: "Rasio Kelengkapan Objek (Completeness Ratio)",
        val: `${formatNum(kt.completeness_ratio_pct, 1)}% (${kt.fitur_terverifikasi}/${kt.fitur_referensi_uji})`,
        pass: kt.status_lulus_completeness,
      },
      {
        label: "Kelengkapan Skema Atribut GeoJSON (9 Atribut)",
        val: `${formatNum(kt.kelengkapan_atribut_geojson_pct, 1)}% (0 atribut kosong)`,
        pass: kt.atribut_kosong === 0,
      },
      {
        label: "Duplikasi Fitur & Koordinat",
        val: `${kt.duplikasi_koordinat + kt.duplikasi_id} error`,
        pass: kt.duplikasi_koordinat + kt.duplikasi_id === 0,
      },
      {
        label: "Validitas Batas Administratif Kota Medan",
        val: `${kt.error_koordinat_keluar_batas} titik keluar batas`,
        pass: kt.error_koordinat_keluar_batas === 0,
      },
      {
        label: "Total Error Topologi & Integritas Geometri",
        val: `${kt.total_error_topologi_duplikasi} error`,
        pass: kt.status_lulus_topologi,
      },
    ];

    document.getElementById("topoList").innerHTML = topoItems
      .map(
        (item) => `
      <div class="topo-row">
        <span>${escapeHtml(item.label)}</span>
        <span class="status-pill ${item.pass ? "status-pass" : "status-fail"} mono">${escapeHtml(item.val)}</span>
      </div>`
      )
      .join("");

    document.getElementById("sdgCards").innerHTML = sdg
      .map(
        (item) => `
      <div class="sdg-item">
        <div class="sdg-item-head">${escapeHtml(item.kode)} &mdash; ${escapeHtml(item.nama)}</div>
        <p class="sdg-item-desc">${escapeHtml(item.deskripsi)}</p>
      </div>`
      )
      .join("");
  }

  // =========================================================================
  // Bootstrap
  // =========================================================================
  document.addEventListener("DOMContentLoaded", () => {
    initTheme();
    initNavigation();
    initMap();
    initFilterAndToolControls();
    loadAllData();
  });
})();
