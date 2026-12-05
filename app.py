"""Dashboard web Flask & REST API untuk Sistem Peringatan Dini Banjir (Raspberry Pi 4)."""

import threading
import time

import psutil
from flask import Flask, jsonify, render_template, request

from database import ambil_alerts, ambil_riwayat, ambil_settings, update_settings

app = Flask(__name__)

# State bersama yang diperbarui oleh main.py
live_state = {
    "waktu": "-",
    "jarak_cm": 0.0,
    "tinggi_cm": 0.0,
    "status": "AMAN",
}
sim_lock = threading.Lock()
sim_wakeup = threading.Event()
sim_state = {
    "aktif": False,
    "preset": None,       # "T1", "T2", "T3", atau None (Sensor Asli)
    "tinggi_cm": 0.0,
    "target_cm": 0.0,
}
alert_manager_ref = None
waktu_mulai = time.time()


def hitung_preset_target(cfg):
    """Hitung target ketinggian air (cm) untuk T1 (Normal), T2 (WASPADA), T3 (BAHAYA)."""
    waspada = float(cfg.get("batas_waspada_cm", 8.0))
    bahaya = float(cfg.get("batas_bahaya_cm", 14.0))
    sensor = float(cfg.get("tinggi_sensor_cm", 25.0))

    t1 = round(max(0.5, min(waspada * 0.4, waspada - 1.5)), 1)
    t2 = round((waspada + bahaya) / 2.0, 1)
    t3 = round(min(sensor, max(bahaya + 1.5, min(sensor - 1.5, bahaya + 4.0))), 1)
    return {"T1": max(0.0, t1), "T2": t2, "T3": t3}


def baca_suhu_cpu():
    try:
        with open("/sys/class/thermal/thermal_zone0/temp") as f:
            return round(int(f.read().strip()) / 1000.0, 1)
    except OSError:
        return None


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/settings")
def settings_page():
    return render_template("settings.html", cfg=ambil_settings())


@app.route("/api/latest")
def api_latest():
    mem = psutil.virtual_memory()
    cfg = ambil_settings()
    with sim_lock:
        sim_info = {
            "aktif": sim_state["aktif"],
            "preset": sim_state["preset"],
            "target_cm": sim_state["target_cm"],
            "presets": hitung_preset_target(cfg),
        }
    return jsonify({
        **live_state,
        "settings": cfg,
        "simulasi": sim_info,
        "system": {
            "cpu_temp": baca_suhu_cpu(),
            "ram_percent": mem.percent,
            "uptime_menit": int((time.time() - waktu_mulai) // 60),
        },
    })


@app.route("/api/history")
def api_history():
    return jsonify(ambil_riwayat(request.args.get("range", "1h")))


@app.route("/api/alerts")
def api_alerts():
    return jsonify(ambil_alerts(25))


@app.route("/api/settings", methods=["POST"])
def api_save_settings():
    data = request.get_json(force=True, silent=True) or {}
    try:
        sensor = float(data["tinggi_sensor_cm"])
        waspada = float(data["batas_waspada_cm"])
        bahaya = float(data["batas_bahaya_cm"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"ok": False, "pesan": "Semua kolom wajib diisi angka."}), 400

    if not (0 < waspada < bahaya < sensor):
        return jsonify({
            "ok": False,
            "pesan": "Syarat: 0 < Waspada < Bahaya < Tinggi Sensor.",
        }), 400

    update_settings(sensor, waspada, bahaya)
    return jsonify({"ok": True, "pesan": "Pengaturan tersimpan!", "settings": ambil_settings()})


@app.route("/api/test-buzzer", methods=["POST"])
def api_test_buzzer():
    if alert_manager_ref:
        alert_manager_ref.tes_buzzer(live_state["status"])
    return jsonify({"ok": True, "pesan": "Buzzer diuji (2x bip)."})


@app.route("/api/simulasi", methods=["POST"])
def api_simulasi():
    data = request.get_json(force=True, silent=True) or {}
    mode = str(data.get("mode", "REAL")).upper().strip()
    cfg = ambil_settings()
    presets = hitung_preset_target(cfg)

    with sim_lock:
        if mode in presets:
            if not sim_state["aktif"]:
                sim_state["tinggi_cm"] = float(live_state.get("tinggi_cm", 0.0))
            sim_state["aktif"] = True
            sim_state["preset"] = mode
            sim_state["target_cm"] = presets[mode]
            if alert_manager_ref:
                alert_manager_ref.waktu_alert_waspada = 0.0
                alert_manager_ref.waktu_alert_bahaya = 0.0
            pesan = f"Simulasi {mode} diaktifkan (target {presets[mode]:.1f} cm)."
        else:
            sim_state["aktif"] = False
            sim_state["preset"] = None
            sim_state["target_cm"] = 0.0
            pesan = "Kembali ke pembacaan Sensor Asli (HC-SR04)."
        sim_info = dict(sim_state, presets=presets)

    sim_wakeup.set()
    return jsonify({"ok": True, "pesan": pesan, "simulasi": sim_info})
