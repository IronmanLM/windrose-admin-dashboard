const state = {
  selectedPlayerId: null,
  members: [],
  memberFilter: "all",
  memberSearch: "",
  logs: [],
  logLevelFilter: "all",
  logSearch: "",
  savedLocations: [],
  livemap: null,
  mapLayers: {
    players: true,
    pois: true,
    nodes: true,
    mobs: true,
    deathMarkers: true,
    drops: true,
  },
  selectedMapPoint: null,
  itemCatalog: null,
  itemCategory: "all",
  itemSearch: "",
  selectedItemPath: null,
  mapCamera: {
    zoom: 1,
    centerX: 500,
    centerY: 350,
    dragging: false,
    moved: false,
    pointerId: null,
    dragStartX: 0,
    dragStartY: 0,
    dragOriginCenterX: 500,
    dragOriginCenterY: 350,
  },
  mapAutoRefresh: {
    enabled: false,
    intervalSeconds: 10,
    timerId: null,
    inFlight: false,
  },
  mapDropMaxAgeMinutes: null,
  locationDraft: null,
};

const membersContainer = document.querySelector("#members");
const logsContainer = document.querySelector("#logs");
const selectedPlayer = document.querySelector("#selected-player");
const characterForm = document.querySelector("#character-form");
const teleportCoordinatesForm = document.querySelector("#teleport-coordinates-form");
const teleportPlayerForm = document.querySelector("#teleport-player-form");
const teleportResult = document.querySelector("#teleport-result");
const memberCount = document.querySelector("#member-count");
const onlineCount = document.querySelector("#online-count");
const selectedZone = document.querySelector("#selected-zone");
const memberSearchInput = document.querySelector("#member-search");
const logSearchInput = document.querySelector("#log-search");
const briefZone = document.querySelector("#brief-zone");
const briefCoordinates = document.querySelector("#brief-coordinates");
const briefStatus = document.querySelector("#brief-status");
const routeOrigin = document.querySelector("#route-origin");
const routeBearing = document.querySelector("#route-bearing");
const useSelectedCoordinatesButton = document.querySelector("#use-selected-coordinates");
const statPreview = document.querySelector("#stat-preview");
const teleportTargets = document.querySelector("#teleport-targets");
const locationForm = document.querySelector("#location-form");
const savedLocationsContainer = document.querySelector("#saved-locations");
const saveCurrentLocationButton = document.querySelector("#save-current-location");
const livemapSvg = document.querySelector("#livemap");
const mapCaption = document.querySelector("#map-caption");
const refreshMapButton = document.querySelector("#refresh-map");
const focusSelectedPlayerButton = document.querySelector("#focus-selected-player");
const clearMapSelectionButton = document.querySelector("#clear-map-selection");
const markCacheRecoveredButton = document.querySelector("#mark-cache-recovered");
const mapAutoRefreshEnabledInput = document.querySelector("#map-auto-refresh-enabled");
const mapAutoRefreshIntervalInput = document.querySelector("#map-auto-refresh-interval");
const mapAutoRefreshStatus = document.querySelector("#map-auto-refresh-status");
const mapDropAgeFilterInput = document.querySelector("#map-drop-age-filter");
const zoomInMapButton = document.querySelector("#zoom-in-map");
const zoomOutMapButton = document.querySelector("#zoom-out-map");
const zoomResetMapButton = document.querySelector("#zoom-reset-map");
const mapLayerButtons = document.querySelectorAll("[data-map-layer]");
const viewTabs = document.querySelectorAll("[data-view]");
const viewPanels = document.querySelectorAll("[data-view-panel]");
const itemSearchInput = document.querySelector("#item-search");
const itemCategorySelect = document.querySelector("#item-category");
const itemList = document.querySelector("#item-list");
const itemDetail = document.querySelector("#item-detail");
const itemSummary = document.querySelector("#item-summary");
const refreshItemsButton = document.querySelector("#refresh-items");

const statLabels = {
  health: "Vie",
  stamina: "Endurance",
  mana: "Mana",
  strength: "Force",
  agility: "Agilite",
  intelligence: "Intelligence",
};

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: {
      "Content-Type": "application/json",
    },
    ...options,
  });

  if (!response.ok) {
    const errorBody = await response.json().catch(() => ({ detail: "Erreur inconnue" }));
    throw new Error(errorBody.detail || "Erreur API");
  }

  if (response.status === 204) {
    return null;
  }

  return response.json();
}

function renderOverview() {
  memberCount.textContent = String(state.members.length);
  onlineCount.textContent = String(state.members.filter((member) => member.online).length);

  const currentMember = state.members.find((member) => member.playerId === state.selectedPlayerId);
  selectedZone.textContent = currentMember?.zone || "Aucune";
  briefZone.textContent = currentMember?.zone || "Aucune";
  briefCoordinates.textContent = currentMember
    ? `X:${currentMember.coordinates.x} Y:${currentMember.coordinates.y} Z:${currentMember.coordinates.z}`
    : "X:- Y:- Z:-";
  briefStatus.textContent = currentMember ? (currentMember.online ? "En mer" : "Au port") : "Hors quart";
  routeOrigin.textContent = currentMember
    ? `${currentMember.displayName} • ${currentMember.zone}`
    : "Aucun membre selectionne";
  renderLiveMap();
}

function updateMapActionState() {
  const selected = state.selectedMapPoint;
  const isRecoverableCache =
    selected &&
    selected.kind === "death" &&
    selected.source === "posthumous_container" &&
    selected.fullName;
  markCacheRecoveredButton.disabled = !isRecoverableCache;
}

function renderMembers() {
  const filteredMembers = state.members.filter((member) => {
    const matchesFilter =
      state.memberFilter === "all" ||
      (state.memberFilter === "online" && member.online) ||
      (state.memberFilter === "offline" && !member.online);

    const haystack = [
      member.displayName,
      member.playerId,
      member.zone,
      member.level,
    ]
      .join(" ")
      .toLowerCase();

    const matchesSearch = haystack.includes(state.memberSearch.toLowerCase());
    return matchesFilter && matchesSearch;
  });

  if (!filteredMembers.length) {
    membersContainer.innerHTML = "<p>Aucun membre disponible.</p>";
    renderOverview();
    return;
  }

  membersContainer.innerHTML = filteredMembers
    .map(
      (member) => `
        <button class="member-card ${member.online ? "online" : ""} ${member.playerId === state.selectedPlayerId ? "active" : ""}" data-player-id="${member.playerId}">
          <strong>${member.displayName}</strong>
          <span class="member-status">${member.online ? "En ligne" : "Hors ligne"} • lvl ${member.level}</span>
          <span class="member-zone">${member.zone}</span>
          <span class="member-coordinates">X:${member.coordinates.x} Y:${member.coordinates.y} Z:${member.coordinates.z}</span>
        </button>
      `
    )
    .join("");

  renderOverview();

  document.querySelectorAll("[data-player-id]").forEach((button) => {
    button.addEventListener("click", () => selectPlayer(button.dataset.playerId));
  });
}

async function loadMembers() {
  state.members = await api("/api/members");
  renderMembers();
  await loadLiveMap();

  if (!state.selectedPlayerId && state.members.length > 0) {
    await selectPlayer(state.members[0].playerId);
  }
}

async function selectPlayer(playerId) {
  state.selectedPlayerId = playerId;
  renderMembers();
  renderQuickTargets();
  const profile = await api(`/api/characters/${playerId}`);
  selectedPlayer.textContent = `${profile.displayName} (${profile.playerId})`;
  renderStatPreview(profile.stats);

  Object.entries(profile.stats).forEach(([key, value]) => {
    const input = characterForm.elements.namedItem(key);
    if (input) {
      input.value = value;
    }
  });
}

function renderStatPreview(stats) {
  statPreview.innerHTML = Object.entries(stats)
    .map(([key, value]) => {
      const safeValue = Number(value) || 0;
      const width = Math.max(8, Math.min(100, safeValue));
      return `
        <article class="stat-meter">
          <div class="stat-meter-head">
            <span>${statLabels[key] || key}</span>
            <strong>${safeValue}</strong>
          </div>
          <div class="stat-meter-track">
            <div class="stat-meter-fill" style="width: ${width}%"></div>
          </div>
        </article>
      `;
    })
    .join("");
}

function updateRouteBearing() {
  const x = Number(teleportCoordinatesForm.elements.namedItem("x").value);
  const y = Number(teleportCoordinatesForm.elements.namedItem("y").value);
  const z = Number(teleportCoordinatesForm.elements.namedItem("z").value);
  if ([x, y, z].some((value) => Number.isNaN(value))) {
    routeBearing.textContent = "En attente d'ordres";
    return;
  }
  routeBearing.textContent = `X:${x} • Y:${y} • Z:${z}`;
}

function clearLocationDraft() {
  state.locationDraft = null;
}

function setLocationDraft(name, coordinates) {
  state.locationDraft = {
    name,
    coordinates: {
      x: Number(coordinates.x),
      y: Number(coordinates.y),
      z: Number(coordinates.z),
    },
  };
}

function setTeleportCoordinates(x, y, z, label = "") {
  teleportCoordinatesForm.elements.namedItem("x").value = Number(x).toFixed(2);
  teleportCoordinatesForm.elements.namedItem("y").value = Number(y).toFixed(2);
  teleportCoordinatesForm.elements.namedItem("z").value = Number(z).toFixed(2);
  clearLocationDraft();
  updateRouteBearing();
  if (label) {
    teleportResult.textContent = label;
  }
}

function renderQuickTargets() {
  const targets = state.members
    .filter((member) => member.playerId !== state.selectedPlayerId)
    .slice(0, 6);

  teleportTargets.innerHTML = targets
    .map(
      (member) => `
        <button class="quick-target" data-target-player-id="${member.playerId}" type="button">
          ${member.displayName}
        </button>
      `
    )
    .join("");

  document.querySelectorAll("[data-target-player-id]").forEach((button) => {
    button.addEventListener("click", () => {
      teleportPlayerForm.elements.namedItem("targetPlayerId").value = button.dataset.targetPlayerId;
    });
  });
}

function renderSavedLocations() {
  if (!state.savedLocations.length) {
    savedLocationsContainer.innerHTML = "<p>Aucun repere enregistre.</p>";
    return;
  }

  savedLocationsContainer.innerHTML = state.savedLocations
    .map(
      (location) => `
        <article class="saved-location">
          <div>
            <strong>${location.name}</strong>
            <span>${location.notes || "Sans note"}</span>
            <span>X:${location.coordinates.x} Y:${location.coordinates.y} Z:${location.coordinates.z}</span>
          </div>
          <div class="saved-location-actions">
            <button type="button" data-load-location="${location.locationId}">Charger</button>
            <button type="button" data-teleport-location="${location.locationId}">Teleporter</button>
            <button type="button" data-delete-location="${location.locationId}">Supprimer</button>
          </div>
        </article>
      `
    )
    .join("");

  document.querySelectorAll("[data-load-location]").forEach((button) => {
    button.addEventListener("click", () => loadLocationIntoForm(button.dataset.loadLocation));
  });
  document.querySelectorAll("[data-teleport-location]").forEach((button) => {
    button.addEventListener("click", () => teleportToSavedLocation(button.dataset.teleportLocation));
  });
  document.querySelectorAll("[data-delete-location]").forEach((button) => {
    button.addEventListener("click", () => deleteLocation(button.dataset.deleteLocation));
  });
}

async function loadLocations() {
  state.savedLocations = await api("/api/locations");
  renderSavedLocations();
}

function loadLocationIntoForm(locationId) {
  const location = state.savedLocations.find((item) => item.locationId === locationId);
  if (!location) {
    return;
  }
  setTeleportCoordinates(
    location.coordinates.x,
    location.coordinates.y,
    location.coordinates.z,
    `Repere charge: ${location.name}.`
  );
}

async function createLocation(event) {
  event.preventDefault();
  const name = String(locationForm.elements.namedItem("name").value || "").trim();
  if (!name) {
    teleportResult.textContent = "Donne un nom au repere avant de l'enregistrer.";
    return;
  }

  const draftCoordinates = state.locationDraft?.coordinates || null;
  const x = draftCoordinates
    ? Number(draftCoordinates.x)
    : Number(teleportCoordinatesForm.elements.namedItem("x").value);
  const y = draftCoordinates
    ? Number(draftCoordinates.y)
    : Number(teleportCoordinatesForm.elements.namedItem("y").value);
  const z = draftCoordinates
    ? Number(draftCoordinates.z)
    : Number(teleportCoordinatesForm.elements.namedItem("z").value);
  if ([x, y, z].some((value) => Number.isNaN(value))) {
    teleportResult.textContent = "Renseigne des coordonnees valides avant l'enregistrement.";
    return;
  }

  await api("/api/locations", {
    method: "POST",
    body: JSON.stringify({
      name,
      notes: String(locationForm.elements.namedItem("notes").value || ""),
      coordinates: { x, y, z },
    }),
  });

  locationForm.reset();
  teleportResult.textContent = draftCoordinates
    ? `Repere enregistre: ${name} depuis le snapshot joueur.`
    : `Repere enregistre: ${name}.`;
  clearLocationDraft();
  await loadLocations();
}

async function deleteLocation(locationId) {
  await api(`/api/locations/${locationId}`, {
    method: "DELETE",
  });
  teleportResult.textContent = "Repere supprime du carnet.";
  await loadLocations();
}

async function teleportToSavedLocation(locationId) {
  const location = state.savedLocations.find((item) => item.locationId === locationId);
  if (!location || !state.selectedPlayerId) {
    return;
  }

  const result = await api("/api/teleports/to-coordinates", {
    method: "POST",
    body: JSON.stringify({
      playerId: state.selectedPlayerId,
      coordinates: location.coordinates,
    }),
  });

  teleportResult.textContent = `${location.name}: ${result.detail}`;
  await loadLogs();
}

async function saveCurrentLocationSnapshot() {
  if (!state.selectedPlayerId) {
    teleportResult.textContent = "Selectionne d'abord un membre pour reutiliser sa position.";
    return;
  }

  state.members = await api("/api/members");
  renderMembers();
  renderQuickTargets();

  const currentMember = state.members.find((member) => member.playerId === state.selectedPlayerId);
  if (!currentMember) {
    teleportResult.textContent = "Selectionne d'abord un membre pour reutiliser sa position.";
    return;
  }

  setTeleportCoordinates(currentMember.coordinates.x, currentMember.coordinates.y, currentMember.coordinates.z);
  setLocationDraft(currentMember.displayName, currentMember.coordinates);
  locationForm.elements.namedItem("name").value = `${currentMember.displayName} - repere`;
  teleportResult.textContent = "Position fraiche du joueur capturee pour le carnet.";
}

async function saveCharacter(event) {
  event.preventDefault();
  if (!state.selectedPlayerId) {
    return;
  }

  const payload = Object.fromEntries(new FormData(characterForm).entries());
  Object.keys(payload).forEach((key) => {
    payload[key] = Number(payload[key]);
  });

  await api(`/api/characters/${state.selectedPlayerId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });

  teleportResult.textContent = "Fiche de personnage mise a jour.";
  renderStatPreview(payload);
  await loadLogs();
}

async function teleportToCoordinates(event) {
  event.preventDefault();
  if (!state.selectedPlayerId) {
    return;
  }

  const form = new FormData(teleportCoordinatesForm);
  const result = await api("/api/teleports/to-coordinates", {
    method: "POST",
    body: JSON.stringify({
      playerId: state.selectedPlayerId,
      coordinates: {
        x: Number(form.get("x")),
        y: Number(form.get("y")),
        z: Number(form.get("z")),
      },
    }),
  });

  teleportResult.textContent = result.detail;
  await loadLogs();
}

async function teleportToPlayer(event) {
  event.preventDefault();
  if (!state.selectedPlayerId) {
    return;
  }

  const form = new FormData(teleportPlayerForm);
  const result = await api("/api/teleports/to-player", {
    method: "POST",
    body: JSON.stringify({
      playerId: state.selectedPlayerId,
      targetPlayerId: form.get("targetPlayerId"),
    }),
  });

  teleportResult.textContent = result.detail;
  await loadLogs();
}

async function loadLogs() {
  state.logs = await api("/api/logs?limit=50");
  renderLogs();
}

async function loadLiveMap() {
  state.livemap = await api("/api/livemap");
  renderLiveMap();
}

async function refreshMapNow() {
  if (state.mapAutoRefresh.inFlight) {
    return;
  }
  state.mapAutoRefresh.inFlight = true;
  try {
    await loadLiveMap();
    if (state.mapAutoRefresh.enabled) {
      mapAutoRefreshStatus.textContent = `Auto • ${state.mapAutoRefresh.intervalSeconds}s`;
    }
  } finally {
    state.mapAutoRefresh.inFlight = false;
  }
}

function updateMapAutoRefreshStatus() {
  mapAutoRefreshEnabledInput.checked = state.mapAutoRefresh.enabled;
  mapAutoRefreshIntervalInput.value = String(state.mapAutoRefresh.intervalSeconds);
  mapAutoRefreshStatus.textContent = state.mapAutoRefresh.enabled
    ? `Auto • ${state.mapAutoRefresh.intervalSeconds}s`
    : "Off";
}

function stopMapAutoRefresh() {
  if (state.mapAutoRefresh.timerId !== null) {
    window.clearInterval(state.mapAutoRefresh.timerId);
    state.mapAutoRefresh.timerId = null;
  }
}

function startMapAutoRefresh() {
  stopMapAutoRefresh();
  if (!state.mapAutoRefresh.enabled) {
    updateMapAutoRefreshStatus();
    return;
  }
  state.mapAutoRefresh.timerId = window.setInterval(() => {
    void refreshMapNow();
  }, state.mapAutoRefresh.intervalSeconds * 1000);
  updateMapAutoRefreshStatus();
}

function clampMapZoom(value) {
  return Math.max(1, Math.min(24, value));
}

function resetMapCamera() {
  state.mapCamera.zoom = 1;
  state.mapCamera.centerX = 500;
  state.mapCamera.centerY = 350;
}

function zoomMap(delta, anchor = { x: 500, y: 350 }) {
  const previousZoom = state.mapCamera.zoom;
  const nextZoom = clampMapZoom(Number((previousZoom * delta).toFixed(3)));
  if (nextZoom === previousZoom) {
    return;
  }

  const worldX = state.mapCamera.centerX + (anchor.x - 500) / previousZoom;
  const worldY = state.mapCamera.centerY + (anchor.y - 350) / previousZoom;
  state.mapCamera.zoom = nextZoom;
  state.mapCamera.centerX = worldX - (anchor.x - 500) / nextZoom;
  state.mapCamera.centerY = worldY - (anchor.y - 350) / nextZoom;
  renderLiveMap();
}

function setMapCenter(x, y) {
  state.mapCamera.centerX = x;
  state.mapCamera.centerY = y;
  renderLiveMap();
}

function renderLiveMap() {
  if (!state.livemap) {
    livemapSvg.innerHTML = "";
    mapCaption.textContent = "Carte en attente de donnees...";
    return;
  }

  const width = 1000;
  const height = 700;
  const padding = 48;
  const viewportCenterX = width / 2;
  const viewportCenterY = height / 2;
  const { bounds } = state.livemap;
  const rangeX = Math.max(1, bounds.maxX - bounds.minX);
  const rangeY = Math.max(1, bounds.maxY - bounds.minY);
  const project = (point) => {
    const px = padding + ((point.x - bounds.minX) / rangeX) * (width - padding * 2);
    const py = padding + ((point.y - bounds.minY) / rangeY) * (height - padding * 2);
    return { x: px, y: py };
  };
  const unproject = (px, py) => {
    const x = bounds.minX + ((px - padding) / (width - padding * 2)) * rangeX;
    const y = bounds.minY + ((py - padding) / (height - padding * 2)) * rangeY;
    return { x, y };
  };
  const applyCamera = (point) => ({
    x: viewportCenterX + (point.x - state.mapCamera.centerX) * state.mapCamera.zoom,
    y: viewportCenterY + (point.y - state.mapCamera.centerY) * state.mapCamera.zoom,
  });
  const unapplyCamera = (point) => ({
    x: state.mapCamera.centerX + (point.x - viewportCenterX) / state.mapCamera.zoom,
    y: state.mapCamera.centerY + (point.y - viewportCenterY) / state.mapCamera.zoom,
  });

  const filteredDrops = filterDropsByAge(state.livemap.drops || []);
  const selectedPlayerName = state.members.find((member) => member.playerId === state.selectedPlayerId)?.displayName;
  const groups = [
    { key: "deathMarkers", radius: 8, className: "death" },
    { key: "drops", radius: 6, className: "death", extraClass: "drop", points: filteredDrops },
    { key: "pois", radius: 4, className: "poi" },
    { key: "nodes", radius: 3, className: "node" },
    { key: "mobs", radius: 4, className: "mob" },
    { key: "players", radius: 7, className: "player" },
  ];

  const gridLines = Array.from({ length: 6 }, (_, index) => {
    const x = padding + (index / 5) * (width - padding * 2);
    const y = padding + (index / 5) * (height - padding * 2);
    const worldX = Math.round(bounds.minX + (index / 5) * rangeX);
    const worldY = Math.round(bounds.minY + (index / 5) * rangeY);
    return `
      <line x1="${x}" y1="${padding}" x2="${x}" y2="${height - padding}"></line>
      <line x1="${padding}" y1="${y}" x2="${width - padding}" y2="${y}"></line>
      <text x="${x + 6}" y="${height - padding + 18}">X ${worldX}</text>
      <text x="${8}" y="${y - 6}">Y ${worldY}</text>
    `;
  }).join("");

  const pointMarkup = groups
    .filter(({ key }) => state.mapLayers[key] !== false)
    .flatMap(({ key, radius, className, extraClass = "", points }) =>
      (points || state.livemap[key] || []).map((point) => {
        const pos = applyCamera(project(point));
        const isSelected = className === "player" && point.name === selectedPlayerName;
        const label =
          className === "player" || className === "death" || className === "drop" || isSelected
            ? `<text x="${pos.x + 12}" y="${pos.y - 10}">${escapeHtml(point.name)}</text>`
            : "";
        const shape =
          extraClass === "drop"
            ? `
              <circle class="hit-area" cx="${pos.x}" cy="${pos.y}" r="${Math.max(radius * 2.6, 14)}"></circle>
              <rect x="${pos.x - radius}" y="${pos.y - radius}" width="${radius * 2}" height="${radius * 2}" rx="2"></rect>
            `
            : className === "death"
              ? `
                <circle class="hit-area" cx="${pos.x}" cy="${pos.y}" r="${Math.max(radius * 2.4, 14)}"></circle>
                <circle cx="${pos.x}" cy="${pos.y}" r="${radius}"></circle>
                <line x1="${pos.x - 4}" y1="${pos.y - 4}" x2="${pos.x + 4}" y2="${pos.y + 4}"></line>
                <line x1="${pos.x + 4}" y1="${pos.y - 4}" x2="${pos.x - 4}" y2="${pos.y + 4}"></line>
              `
              : `
                <circle class="hit-area" cx="${pos.x}" cy="${pos.y}" r="${Math.max(radius * 2.2, 12)}"></circle>
                <circle cx="${pos.x}" cy="${pos.y}" r="${radius}"></circle>
              `;
        const timestamp = point.detectedAt || point.updatedAt ? ` • ${point.detectedAt || point.updatedAt}` : "";
        const pointClasses = [className];
        if (extraClass) pointClasses.push(extraClass);
        if (extraClass === "drop" && point.active) pointClasses.push("recent");
        if (isSelected) pointClasses.push("selected");
        return `
          <g class="map-point ${pointClasses.join(" ")}" data-map-kind="${extraClass || className}" data-map-name="${escapeHtml(point.name)}" data-map-x="${point.x}" data-map-y="${point.y}" data-map-z="${point.z}" data-map-source="${point.source || ""}" data-map-full-name="${escapeHtml(point.fullName || "")}" data-map-stale="${point.stale ? "true" : "false"}">
            ${shape}
            <title>${escapeHtml(point.name)} • X:${Math.round(point.x)} Y:${Math.round(point.y)} Z:${Math.round(point.z)}${escapeHtml(timestamp)}</title>
            ${label}
          </g>
        `;
      })
    )
    .join("");

  const selectionMarkup = state.selectedMapPoint
    ? (() => {
        const pos = applyCamera(project(state.selectedMapPoint));
        return `
          <g class="map-selection">
            <circle cx="${pos.x}" cy="${pos.y}" r="12"></circle>
            <text x="${pos.x + 16}" y="${pos.y - 12}">
              X:${Math.round(state.selectedMapPoint.x)} Y:${Math.round(state.selectedMapPoint.y)} Z:${Math.round(state.selectedMapPoint.z)}
            </text>
          </g>
        `;
      })()
    : "";

  livemapSvg.innerHTML = `
    <g class="chart-grid">
      <rect x="0" y="0" width="${width}" height="${height}" rx="24"></rect>
      ${gridLines}
    </g>
    ${pointMarkup}
    ${selectionMarkup}
  `;

  mapCaption.textContent =
    `${state.livemap.meta.playerCount} joueur(x), ${filteredDrops.length}/${state.livemap.meta.dropCount || 0} drop(s), ${state.livemap.meta.poiCount} POI, ${state.livemap.meta.nodeCount} ressources, ${state.livemap.meta.mobCount} creatures, ${state.livemap.meta.deathCount || 0} marqueur(s) de mort • zoom ${state.mapCamera.zoom.toFixed(1)}x.`;

  livemapSvg.querySelectorAll(".map-point").forEach((node) => {
    node.addEventListener("click", (event) => {
      if (state.mapCamera.moved) {
        return;
      }
      event.stopPropagation();
      const target = event.currentTarget;
      const x = Number(target.dataset.mapX);
      const y = Number(target.dataset.mapY);
      const z = Number(target.dataset.mapZ);
      const kind = target.dataset.mapKind;
      const name = target.dataset.mapName;
      state.selectedMapPoint = {
        x,
        y,
        z,
        name,
        kind,
        source: target.dataset.mapSource || null,
        fullName: target.dataset.mapFullName || null,
        stale: target.dataset.mapStale === "true",
      };
      setTeleportCoordinates(x, y, z, `${name} selectionne sur la carte.`);
      renderLiveMap();
    });
  });

  livemapSvg.onclick = (event) => {
    if (state.mapCamera.moved) {
      return;
    }
    const rect = livemapSvg.getBoundingClientRect();
    const viewX = (event.clientX - rect.left) * (width / rect.width);
    const viewY = (event.clientY - rect.top) * (height / rect.height);
    const basePoint = unapplyCamera({ x: viewX, y: viewY });
    if (
      basePoint.x < padding ||
      basePoint.x > width - padding ||
      basePoint.y < padding ||
      basePoint.y > height - padding
    ) {
      return;
    }
    const coords = unproject(basePoint.x, basePoint.y);
    const currentZ = Number(teleportCoordinatesForm.elements.namedItem("z").value);
    state.selectedMapPoint = {
      x: coords.x,
      y: coords.y,
      z: Number.isNaN(currentZ) ? 0 : currentZ,
      name: "Point carte",
      kind: "custom",
    };
    setTeleportCoordinates(coords.x, coords.y, state.selectedMapPoint.z, "Point choisi sur la carte.");
    renderLiveMap();
  };

  livemapSvg.onwheel = (event) => {
    event.preventDefault();
    const rect = livemapSvg.getBoundingClientRect();
    const anchor = {
      x: (event.clientX - rect.left) * (width / rect.width),
      y: (event.clientY - rect.top) * (height / rect.height),
    };
    zoomMap(event.deltaY < 0 ? 1.35 : 1 / 1.35, anchor);
  };

  livemapSvg.onpointerdown = (event) => {
    if (state.mapCamera.zoom <= 1) {
      return;
    }
    const rect = livemapSvg.getBoundingClientRect();
    state.mapCamera.dragging = false;
    state.mapCamera.moved = false;
    state.mapCamera.pointerId = event.pointerId;
    state.mapCamera.dragStartX = (event.clientX - rect.left) * (width / rect.width);
    state.mapCamera.dragStartY = (event.clientY - rect.top) * (height / rect.height);
    state.mapCamera.dragOriginCenterX = state.mapCamera.centerX;
    state.mapCamera.dragOriginCenterY = state.mapCamera.centerY;
  };

  livemapSvg.onpointermove = (event) => {
    if (state.mapCamera.pointerId !== event.pointerId) {
      return;
    }
    const rect = livemapSvg.getBoundingClientRect();
    const currentX = (event.clientX - rect.left) * (width / rect.width);
    const currentY = (event.clientY - rect.top) * (height / rect.height);
    const dx = (currentX - state.mapCamera.dragStartX) / state.mapCamera.zoom;
    const dy = (currentY - state.mapCamera.dragStartY) / state.mapCamera.zoom;
    const moveDistance = Math.abs(currentX - state.mapCamera.dragStartX) + Math.abs(currentY - state.mapCamera.dragStartY);
    if (!state.mapCamera.dragging) {
      if (moveDistance < 8) {
        return;
      }
      state.mapCamera.dragging = true;
      state.mapCamera.moved = true;
      livemapSvg.classList.add("is-dragging");
      livemapSvg.setPointerCapture(event.pointerId);
    }
    state.mapCamera.centerX = state.mapCamera.dragOriginCenterX - dx;
    state.mapCamera.centerY = state.mapCamera.dragOriginCenterY - dy;
    renderLiveMap();
  };

  livemapSvg.onpointerup = () => {
    state.mapCamera.dragging = false;
    state.mapCamera.pointerId = null;
    livemapSvg.classList.remove("is-dragging");
    window.setTimeout(() => {
      state.mapCamera.moved = false;
    }, 0);
  };

  livemapSvg.onpointercancel = livemapSvg.onpointerup;
  updateMapActionState();
}

function filterDropsByAge(drops) {
  if (!Array.isArray(drops)) {
    return [];
  }
  if (state.mapDropMaxAgeMinutes === null) {
    return drops;
  }
  const cutoff = Date.now() - state.mapDropMaxAgeMinutes * 60 * 1000;
  return drops.filter((drop) => {
    const updatedAt = Date.parse(drop.updatedAt || "");
    if (Number.isNaN(updatedAt)) {
      return true;
    }
    return updatedAt >= cutoff;
  });
}

function focusSelectedPlayerOnMap() {
  const currentMember = state.members.find((member) => member.playerId === state.selectedPlayerId);
  if (!currentMember || !state.livemap) {
    return;
  }
  setView("command");
  const width = 1000;
  const height = 700;
  const padding = 48;
  const { bounds } = state.livemap;
  const rangeX = Math.max(1, bounds.maxX - bounds.minX);
  const rangeY = Math.max(1, bounds.maxY - bounds.minY);
  const px = padding + ((currentMember.coordinates.x - bounds.minX) / rangeX) * (width - padding * 2);
  const py = padding + ((currentMember.coordinates.y - bounds.minY) / rangeY) * (height - padding * 2);
  if (state.mapCamera.zoom < 8) {
    state.mapCamera.zoom = 8;
  }
  setMapCenter(px, py);
}

function clearMapSelection() {
  state.selectedMapPoint = null;
  renderLiveMap();
  teleportResult.textContent = "Selection carte effacee.";
}

async function markSelectedCacheRecovered() {
  const selected = state.selectedMapPoint;
  if (!selected || selected.kind !== "death" || selected.source !== "posthumous_container" || !selected.fullName) {
    teleportResult.textContent = "Selectionne un cache post-mortem sur la carte.";
    return;
  }

  await api("/api/posthumous/recover", {
    method: "POST",
    body: JSON.stringify({ fullName: selected.fullName }),
  });

  state.selectedMapPoint = null;
  await loadLiveMap();
  teleportResult.textContent = `${selected.name} masque comme recupere.`;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function renderLogs() {
  const filteredLogs = state.logs.filter((entry) => {
    const entryLevel = entry.level.toLowerCase();
    const matchesLevel =
      state.logLevelFilter === "all" ||
      entryLevel === state.logLevelFilter.toLowerCase() ||
      (state.logLevelFilter === "warn" && entryLevel === "warning");

    const haystack = `${entry.timestamp} ${entry.level} ${entry.source} ${entry.message}`.toLowerCase();
    const matchesSearch = haystack.includes(state.logSearch.toLowerCase());
    return matchesLevel && matchesSearch;
  });

  logsContainer.innerHTML = filteredLogs
    .map(
      (entry) =>
        `<span class="log-line ${entry.level.toLowerCase()}">[${entry.timestamp}] ${entry.level} ${entry.source}: ${entry.message}</span>`
    )
    .join("\n");
}

function getVisibleCatalogItems() {
  if (!state.itemCatalog) {
    return [];
  }

  const categories =
    state.itemCategory === "all"
      ? state.itemCatalog.categories
      : state.itemCatalog.categories.filter((category) => category.key === state.itemCategory);

  const search = state.itemSearch.toLowerCase();
  return categories.flatMap((category) =>
    category.items
      .filter((item) => {
        if (!search) {
          return true;
        }
        return [
          item.short_name,
          item.asset_name,
          item.asset_path,
          item.subcategory,
          category.label,
        ]
          .join(" ")
          .toLowerCase()
          .includes(search);
      })
      .map((item) => ({
        ...item,
        categoryLabel: category.label,
        categoryKey: category.key,
      }))
  );
}

function renderItemCategoryOptions() {
  if (!state.itemCatalog) {
    itemCategorySelect.innerHTML = '<option value="all">Toutes les categories</option>';
    return;
  }

  itemCategorySelect.innerHTML = [
    '<option value="all">Toutes les categories</option>',
    ...state.itemCatalog.categories.map(
      (category) =>
        `<option value="${category.key}">${category.label} (${category.count})</option>`
    ),
  ].join("");
  itemCategorySelect.value = state.itemCategory;
}

function renderItemSummary() {
  if (!state.itemCatalog) {
    itemSummary.innerHTML = "";
    return;
  }

  const counts = state.itemCatalog.counts || {};
  itemSummary.innerHTML = `
    <article class="object-summary-card">
      <span>Inventaire recense</span>
      <strong>${counts.inventory_items || 0}</strong>
    </article>
    <article class="object-summary-card">
      <span>Build / structures</span>
      <strong>${counts.building_assets || 0}</strong>
    </article>
    <article class="object-summary-card">
      <span>Loot tables</span>
      <strong>${counts.loot_tables || 0}</strong>
    </article>
    <article class="object-summary-card">
      <span>Scenario assets</span>
      <strong>${counts.scenario_assets || 0}</strong>
    </article>
  `;
}

function renderItemDetail() {
  const items = getVisibleCatalogItems();
  const selectedItem =
    items.find((item) => item.asset_path === state.selectedItemPath) || items[0] || null;

  if (!selectedItem) {
    itemDetail.innerHTML = "<p>Aucun objet ne correspond au filtre courant.</p>";
    return;
  }

  state.selectedItemPath = selectedItem.asset_path;
  itemDetail.innerHTML = `
    <h3>${escapeHtml(selectedItem.short_name)}</h3>
    <dl>
      <dt>Categorie</dt>
      <dd>${escapeHtml(selectedItem.categoryLabel)}</dd>
      <dt>Sous-type</dt>
      <dd>${escapeHtml(selectedItem.subcategory)}</dd>
      <dt>Nom asset</dt>
      <dd>${escapeHtml(selectedItem.asset_name)}</dd>
    </dl>
    <code>${escapeHtml(selectedItem.asset_path)}</code>
  `;
}

function renderItemList() {
  const items = getVisibleCatalogItems();

  if (!items.length) {
    itemList.innerHTML = "<p>Aucun objet ne correspond au filtre courant.</p>";
    itemDetail.innerHTML = "<p>Aucun objet ne correspond au filtre courant.</p>";
    return;
  }

  itemList.innerHTML = items
    .slice(0, 250)
    .map(
      (item) => `
        <button class="item-card ${item.asset_path === state.selectedItemPath ? "is-active" : ""}" type="button" data-item-path="${escapeHtml(item.asset_path)}">
          <strong>${escapeHtml(item.short_name)}</strong>
          <span>${escapeHtml(item.categoryLabel)} • ${escapeHtml(item.subcategory)}</span>
          <span>${escapeHtml(item.asset_path)}</span>
        </button>
      `
    )
    .join("");

  itemList.querySelectorAll("[data-item-path]").forEach((button) => {
    button.addEventListener("click", () => {
      state.selectedItemPath = button.dataset.itemPath;
      renderItemList();
      renderItemDetail();
    });
  });

  renderItemDetail();
}

async function loadItemCatalog() {
  state.itemCatalog = await api("/api/items/catalog");
  renderItemCategoryOptions();
  renderItemSummary();
  renderItemList();
}

function setView(view) {
  viewTabs.forEach((button) => {
    button.classList.toggle("is-active", button.dataset.view === view);
  });
  viewPanels.forEach((panel) => {
    panel.classList.toggle("is-active", panel.dataset.viewPanel === view);
  });
}

document.querySelector("#refresh-members").addEventListener("click", loadMembers);
document.querySelector("#refresh-logs").addEventListener("click", loadLogs);
refreshMapButton.addEventListener("click", () => {
  void refreshMapNow();
});
refreshItemsButton.addEventListener("click", loadItemCatalog);
focusSelectedPlayerButton.addEventListener("click", focusSelectedPlayerOnMap);
markCacheRecoveredButton.addEventListener("click", () => {
  void markSelectedCacheRecovered();
});
zoomInMapButton.addEventListener("click", () => zoomMap(1.6));
zoomOutMapButton.addEventListener("click", () => zoomMap(1 / 1.6));
zoomResetMapButton.addEventListener("click", () => {
  resetMapCamera();
  renderLiveMap();
});
mapAutoRefreshEnabledInput.addEventListener("change", (event) => {
  state.mapAutoRefresh.enabled = event.target.checked;
  startMapAutoRefresh();
});
mapAutoRefreshIntervalInput.addEventListener("change", (event) => {
  const parsed = Number(event.target.value);
  state.mapAutoRefresh.intervalSeconds = Number.isNaN(parsed) ? 10 : Math.max(2, Math.min(300, parsed));
  startMapAutoRefresh();
});
mapDropAgeFilterInput.addEventListener("change", (event) => {
  const value = event.target.value;
  state.mapDropMaxAgeMinutes = value === "all" ? null : Number(value);
  renderLiveMap();
});
characterForm.addEventListener("submit", saveCharacter);
teleportCoordinatesForm.addEventListener("submit", teleportToCoordinates);
teleportPlayerForm.addEventListener("submit", teleportToPlayer);
locationForm.addEventListener("submit", createLocation);
memberSearchInput.addEventListener("input", (event) => {
  state.memberSearch = event.target.value.trim();
  renderMembers();
});
logSearchInput.addEventListener("input", (event) => {
  state.logSearch = event.target.value.trim();
  renderLogs();
});
document.querySelectorAll("[data-filter]").forEach((button) => {
  button.addEventListener("click", () => {
    state.memberFilter = button.dataset.filter;
    document
      .querySelectorAll("[data-filter]")
      .forEach((segment) => segment.classList.toggle("is-active", segment === button));
    renderMembers();
  });
});
document.querySelectorAll("[data-log-level]").forEach((button) => {
  button.addEventListener("click", () => {
    state.logLevelFilter = button.dataset.logLevel;
    document
      .querySelectorAll("[data-log-level]")
      .forEach((segment) => segment.classList.toggle("is-active", segment === button));
    renderLogs();
  });
});
["x", "y", "z"].forEach((name) => {
  teleportCoordinatesForm.elements.namedItem(name).addEventListener("input", () => {
    clearLocationDraft();
    updateRouteBearing();
  });
});
useSelectedCoordinatesButton.addEventListener("click", () => {
  const currentMember = state.members.find((member) => member.playerId === state.selectedPlayerId);
  if (!currentMember) {
    return;
  }
  setTeleportCoordinates(
    currentMember.coordinates.x,
    currentMember.coordinates.y,
    currentMember.coordinates.z,
    "Coordonnees du joueur recopiees dans la route."
  );
});
saveCurrentLocationButton.addEventListener("click", () => {
  void saveCurrentLocationSnapshot();
});
clearMapSelectionButton.addEventListener("click", clearMapSelection);
mapLayerButtons.forEach((button) => {
  button.addEventListener("click", () => {
    const key = button.dataset.mapLayer;
    state.mapLayers[key] = !state.mapLayers[key];
    button.classList.toggle("is-active", state.mapLayers[key]);
    renderLiveMap();
  });
});
viewTabs.forEach((button) => {
  button.addEventListener("click", () => setView(button.dataset.view));
});
itemSearchInput.addEventListener("input", (event) => {
  state.itemSearch = event.target.value.trim();
  renderItemList();
});
itemCategorySelect.addEventListener("change", (event) => {
  state.itemCategory = event.target.value;
  state.selectedItemPath = null;
  renderItemList();
});

await loadMembers();
await loadLogs();
await loadLocations();
await loadItemCatalog();
updateMapAutoRefreshStatus();
