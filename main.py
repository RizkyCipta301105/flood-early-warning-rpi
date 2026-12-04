#!/usr/bin/env python3
# ============================================================
# PROGRAM UTAMA - Sistem Peringatan Dini Banjir (Raspberry Pi 4)
# ============================================================
import threading
import time
from datetime import datetime

import app as web_app
from alert import AlertManager, tentukan_status
from config import INTERVAL_BACA_DTK, INTERVAL_SIMPAN_DB_DTK, WEB_HOST, WEB_PORT
from database import ambil_settings, init_db, simpan_alert, simpan_reading
from display import FloodDisplay
from sensor import WaterSensor


def jalankan_flask():
    web_app.app.run(host=WEB_HOST, port=WEB_PORT, debug=False, use_reloader=False)


def main():
    init_db()
    sensor = WaterSensor()
    display = FloodDisplay()
    alert = AlertManager()
    web_app.alert_manager_ref = alert
    alert.mulai_bot_perintah(lambda: web_app.live_state)

    threading.Thread(target=jalankan_flask, daemon=True).start()
    print(f"[WEB] Dashboard aktif di http://<ip-pi>:{WEB_PORT}", flush=True)

    status_sekarang = None   # None -> loop pertama dianggap "berubah", LED langsung diset
    waktu_simpan_terakhir = 0.0
    bergerak_sebelumnya = False

    try:
        while True:
            web_app.sim_wakeup.clear()
            cfg = ambil_settings()

            with web_app.sim_lock:
                mode_sim = web_app.sim_state["aktif"]
                preset_sim = web_app.sim_state["preset"]
                if mode_sim:
                    cur = web_app.sim_state["tinggi_cm"]
                    tgt = web_app.sim_state["target_cm"]
                    selisih = tgt - cur
                    langkah = 1.8
                    if abs(selisih) <= langkah:
                        tinggi = round(tgt, 1)
                        sedang_bergerak = False
                    else:
                        tinggi = round(cur + (langkah if selisih > 0 else -langkah), 1)
                        sedang_bergerak = True
                    web_app.sim_state["tinggi_cm"] = tinggi
                    jarak = round(max(0.0, cfg["tinggi_sensor_cm"] - tinggi), 1)

            if not mode_sim:
                jarak, tinggi = sensor.baca(cfg["tinggi_sensor_cm"])
                sedang_bergerak = False

            status_baru = tentukan_status(
                tinggi, status_sekarang, cfg["batas_waspada_cm"], cfg["batas_bahaya_cm"]
            )
            berubah = (status_baru != status_sekarang)
            baru_sampai_target = (bergerak_sebelumnya and not sedang_bergerak)
            bergerak_sebelumnya = sedang_bergerak
            status_sekarang = status_baru

            web_app.live_state.update({
                "waktu": datetime.now().strftime("%H:%M:%S"),
                "jarak_cm": jarak,
                "tinggi_cm": tinggi,
                "status": status_sekarang,
            })
            display.update(tinggi, jarak, status_sekarang)

            # LED & buzzer hanya diubah saat status berubah,
            # supaya pola bip WASPADA tidak ke-reset tiap siklus.
            if berubah:
                alert.terapkan_output(status_sekarang)

            # Saat simulasi masih bergerak naik/turun, tunggu sampai mencapai target
            # supaya Telegram tidak mengirim alert perantara (misal T1 langsung ke T3).
            if not sedang_bergerak:
                alert.proses_notifikasi(status_sekarang, tinggi, simpan_alert)

            if (berubah or baru_sampai_target
                    or (time.time() - waktu_simpan_terakhir >= INTERVAL_SIMPAN_DB_DTK)):
                simpan_reading(jarak, tinggi, status_sekarang)
                waktu_simpan_terakhir = time.time()

            label_mode = f"SIM:{preset_sim}" if mode_sim else "REAL"
            print(f"[{web_app.live_state['waktu']}][{label_mode}] Tinggi: {tinggi:4.1f} cm | "
                  f"Jarak: {jarak:5.1f} cm | Status: {status_sekarang}", flush=True)

            jeda = 0.45 if (mode_sim and sedang_bergerak) else INTERVAL_BACA_DTK
            web_app.sim_wakeup.wait(timeout=jeda)
    except KeyboardInterrupt:
        print("\nProgram dihentikan (Ctrl+C).")
    finally:
        alert.matikan_semua()


if __name__ == "__main__":
    main()
