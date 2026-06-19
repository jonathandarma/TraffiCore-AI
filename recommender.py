from trafficore_flask.models import CongestionLevel, RoadSegment, RoadType, ScenarioType


class RecommendationEngine:
    def recommend(
        self,
        congestion_level: CongestionLevel,
        accident_risk: float,
        segment: RoadSegment,
        scenario: ScenarioType,
    ) -> list[str]:
        recommendations: list[str] = []

        if congestion_level in {CongestionLevel.BUSY, CongestionLevel.JAMMED}:
            recommendations.append("Tambah durasi lampu hijau 10-20 detik pada koridor utama.")
            recommendations.append("Aktifkan papan informasi elektronik untuk peringatan kemacetan.")

        if accident_risk >= 0.75:
            recommendations.append("Kirim petugas ke titik risiko tinggi.")
            recommendations.append("Siagakan ambulans atau kendaraan respons cepat di area terdekat.")
        elif accident_risk >= 0.55:
            recommendations.append("Tingkatkan pemantauan CCTV dan sensor pada ruas ini.")

        if scenario == ScenarioType.HEAVY_RAIN:
            recommendations.append("Tampilkan peringatan hujan deras dan imbauan mengurangi kecepatan.")
        if scenario == ScenarioType.ROAD_CLOSED:
            recommendations.append("Alihkan arus ke rute alternatif dan batasi akses menuju ruas tertutup.")
        if scenario == ScenarioType.BIG_EVENT:
            recommendations.append("Siapkan rekayasa lalu lintas sebelum dan sesudah acara.")

        if segment.road_type == RoadType.TOLL:
            recommendations.append("Koordinasikan informasi dengan operator jalan tol dan rest area.")

        return recommendations or ["Pertahankan monitoring normal dan evaluasi ulang dalam 15 menit."]

