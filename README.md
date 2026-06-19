# TraffiCore AI Flask

Spatio-Temporal Traffic Intelligence Platform for Traffic Forecasting & Accident Prevention.

## Deskripsi Singkat

TraffiCore AI Flask adalah aplikasi web berbasis Flask untuk memprediksi kondisi lalu lintas 15-60 menit ke depan, menghitung risiko kecelakaan, memberikan explainable AI, dan menghasilkan rekomendasi operasional bagi traffic control center, operator jalan, dan smart city command center.

Versi ini menggunakan dataset graph `.npz` yang sesuai untuk pendekatan STGNN. Dataset tabular CSV hanya digunakan sebagai seed mentah untuk membangun graph time-series.

## Fitur Utama

- Dashboard web berbasis Flask.
- REST API untuk prediksi traffic dan simulasi skenario.
- Dataset STGNN berbentuk graph `.npz`.
- Input graph:
  - `x`: `[time, nodes, features]`
  - `y`: `[time, nodes, targets]`
  - `edge_index`: `[2, edges]`
  - `edge_attr`: `[edges, edge_features]`
  - `adjacency`: `[nodes, nodes]`
- Prediksi kondisi lalu lintas 15, 30, dan 60 menit.
- Accident risk prediction.
- Explainable AI faktor risiko.
- Recommendation engine.
- Scenario simulation:
  - normal
  - heavy rain
  - big event
  - road closed
  - volume spike
- Seed dataset jalan Indonesia.
- Docker deploy.
- Render deploy config.
- GitHub Actions CI.

## Teknologi Yang Digunakan

- Python 3.12
- Flask
- Pydantic v2
- NumPy
- Pandas
- Gunicorn
- pytest
- Ruff
- Black
- Docker

## Cara Menjalankan Aplikasi

### 1. Install Dependency

```bash
cd outputs/trafficore-ai-flask
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

### 2. Build Dataset Graph NPZ

File `data/traffic_graph.npz` sudah disediakan. Jika ingin membuat ulang:

```bash
python scripts\build_graph_npz.py
```

### 3. Jalankan Flask

```bash
python app.py
```

Aplikasi berjalan di:

```text
http://localhost:5000
```

API healthcheck:

```text
http://localhost:5000/api/health
```

### 4. Jalankan Dengan Docker

```bash
docker build -t trafficore-ai-flask .
docker run -p 5000:5000 trafficore-ai-flask
```

Atau:

```bash
docker compose up --build
```

## Deploy Gratis Ke Render

Repository ini sudah memiliki:

```text
render.yaml
```

Langkah deploy:

1. Push folder ini ke GitHub.
2. Buka Render.
3. Pilih **New +** lalu **Blueprint**.
4. Pilih repository.
5. Render akan membaca `render.yaml` dan membuat web service Flask.

Healthcheck:

```text
/health
```

## Endpoint API

```text
GET  /api/health
GET  /api/roads
GET  /api/graph/metadata
GET  /api/traffic/latest/<segment_id>
POST /api/forecast
POST /api/simulate
```

Contoh request:

```json
{
  "segment_id": "JKT-001",
  "horizon_minutes": 30,
  "scenario": "normal"
}
```

## Struktur Project

```text
trafficore-ai-flask/
  app.py
  README.md
  pyproject.toml
  requirements.txt
  Dockerfile
  docker-compose.yml
  render.yaml
  data/
    traffic_graph.npz
    seed_road_segments.csv
    seed_traffic_observations.csv
    seed_accidents.csv
  scripts/
    build_graph_npz.py
  src/
    trafficore_flask/
      __init__.py
      datasets.py
      graph_dataset.py
      models.py
      predictor.py
      recommender.py
      simulator.py
      web.py
  templates/
    index.html
  static/
    styles.css
    app.js
  tests/
    test_predictor.py
```
