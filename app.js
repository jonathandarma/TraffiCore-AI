const roadSelect = document.querySelector("#roadSelect");
const horizon = document.querySelector("#horizon");
const scenario = document.querySelector("#scenario");
const latest = document.querySelector("#latest");
const graphMeta = document.querySelector("#graphMeta");

const speed = document.querySelector("#speed");
const volume = document.querySelector("#volume");
const density = document.querySelector("#density");
const risk = document.querySelector("#risk");
const roadName = document.querySelector("#roadName");
const congestionBadge = document.querySelector("#congestionBadge");
const summary = document.querySelector("#summary");
const xai = document.querySelector("#xai");
const recommendations = document.querySelector("#recommendations");

let roads = [];

async function getJson(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

async function postJson(path, payload) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

async function init() {
  roads = await getJson("/api/roads");
  roadSelect.innerHTML = roads
    .map((road) => `<option value="${road.segment_id}">${road.road_name} - ${road.city}</option>`)
    .join("");

  const meta = await getJson("/api/graph/metadata");
  graphMeta.innerHTML = `
    <strong>x</strong>: ${meta.time_steps} x ${meta.nodes} x ${meta.features}<br>
    <strong>targets</strong>: ${meta.targets}<br>
    <strong>edges</strong>: ${meta.edges}<br>
    <strong>features</strong>: ${meta.feature_names.join(", ")}
  `;

  await loadLatest();
}

async function loadLatest() {
  const item = await getJson(`/api/traffic/latest/${roadSelect.value}`);
  latest.innerHTML = `
    Speed: <strong>${item.speed_kmh} km/h</strong><br>
    Volume: <strong>${item.volume.toLocaleString()}</strong><br>
    Density: <strong>${Math.round(item.density * 100)}%</strong><br>
    Weather: <strong>${item.weather_desc}</strong>
  `;
}

async function runForecast(endpoint = "/api/forecast") {
  const result = await postJson(endpoint, {
    segment_id: roadSelect.value,
    horizon_minutes: Number(horizon.value),
    scenario: scenario.value
  });

  const forecast = result.simulated ?? result;
  renderForecast(forecast);

  if (result.summary) {
    summary.textContent = result.summary;
  }
}

function renderForecast(result) {
  speed.textContent = `${result.predicted_speed_kmh} km/h`;
  volume.textContent = result.predicted_volume.toLocaleString();
  density.textContent = `${Math.round(result.predicted_density * 100)}%`;
  risk.textContent = `${Math.round(result.accident_risk * 100)}%`;
  roadName.textContent = `${result.segment.road_name} - ${result.segment.city}`;
  congestionBadge.textContent = result.congestion_level;
  congestionBadge.className = `badge ${result.congestion_level}`;
  summary.textContent = `Prediksi ${result.horizon_minutes} menit ke depan dengan risiko kecelakaan sekitar ${Math.round(result.accident_risk * 100)}%.`;

  xai.innerHTML = result.xai_factors
    .map(
      (factor) => `
      <div class="factor">
        <strong>${factor.name} - ${Math.round(factor.contribution * 100)}%</strong>
        <div class="bar"><span style="width:${Math.round(factor.contribution * 100)}%"></span></div>
        <p>${factor.reason}</p>
      </div>
    `
    )
    .join("");

  recommendations.innerHTML = result.recommendations
    .map((item) => `<li>${item}</li>`)
    .join("");
}

roadSelect.addEventListener("change", loadLatest);
document.querySelector("#runForecast").addEventListener("click", () => runForecast("/api/forecast"));
document.querySelector("#runSimulation").addEventListener("click", () => runForecast("/api/simulate"));

init().catch((error) => {
  summary.textContent = `Error: ${error.message}`;
});

