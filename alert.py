import threading
import time

import requests
from gpiozero import LED, PWMOutputDevice

import config
from config import (
    BOT_TOKEN, CHAT_ID, HYSTERESIS_CM,
    PIN_BUZZER, PIN_LED_HIJAU, PIN_LED_KUNING, PIN_LED_MERAH,
)

API_BASE = f"https://api.telegram.org/bot{BOT_TOKEN}"
LEVEL_ORDER = {"AMAN": 0, "WASPADA": 1, "BAHAYA": 2}

# Dukung 1 CHAT_ID atau banyak CHAT_IDS (list akun/grup)
_raw_ids = getattr(config, "CHAT_IDS", None)
if _raw_ids:
    TARGET_CHAT_IDS = [int(x) for x in _raw_ids]
elif CHAT_ID:
    TARGET_CHAT_IDS = [int(CHAT_ID)]
else:
    TARGET_CHAT_IDS = []

TELEGRAM_AKTIF = ":" in BOT_TOKEN and bool(TARGET_CHAT_IDS)
JEDA_ALERT_WASPADA_DTK = getattr(config, "JEDA_ALERT_WASPADA_DTK", 15)
JEDA_ALERT_BAHAYA_DTK = getattr(config, "JEDA_ALERT_BAHAYA_DTK", 30)


def tentukan_status(tinggi_cm, status_lama, batas_waspada, batas_bahaya):
    """Hitung status dengan hysteresis agar tidak berkedip di garis batas."""
    if tinggi_cm > batas_bahaya:
        return "BAHAYA"
    if status_lama == "BAHAYA" and tinggi_cm >= (batas_bahaya - HYSTERESIS_CM):
        return "BAHAYA"
    if tinggi_cm >= batas_waspada:
        return "WASPADA"
    if status_lama == "WASPADA" and tinggi_cm >= (batas_waspada - HYSTERESIS_CM):
        return "WASPADA"
    return "AMAN"


class PassiveBuzzer:
    """Driver buzzer (pasif PWM atau aktif DC) via gpiozero/lgpio."""

    def __init__(self, pin, default_freq=2000, pasif=None):
        self.pin = pin
        if pasif is None:
            pasif = getattr(config, "BUZZER_PASIF", True)
        self.pasif = bool(pasif)
        if self.pasif:
            self._dev = PWMOutputDevice(self.pin, initial_value=0, frequency=default_freq)
        else:
            self._dev = LED(self.pin)
        self._stop_evt = threading.Event()
        self._thread = None
        self._lock = threading.Lock()

    def _nyala_hw(self, freq):
        if self.pasif:
            self._dev.frequency = freq
            self._dev.value = 0.5
        else:
            self._dev.on()

    def _mati_hw(self):
        if self.pasif:
            self._dev.value = 0
        else:
            self._dev.off()

    def _stop_pattern(self):
        self._stop_evt.set()
        if self._thread and self._thread.is_alive() and self._thread is not threading.current_thread():
            self._thread.join(timeout=1.5)
        self._thread = None

    def off(self):
        with self._lock:
            self._stop_pattern()
            self._mati_hw()

    def on(self, freq=2000):
        with self._lock:
            self._stop_pattern()
            self._nyala_hw(freq)

    def beep(self, on_time=0.25, off_time=1.0, freq=2000, n=None):
        with self._lock:
            self._stop_pattern()
            self._stop_evt = threading.Event()
            evt = self._stop_evt

            def _run():
                count = 0
                while not evt.is_set():
                    self._nyala_hw(freq)
                    if evt.wait(on_time):
                        break
                    self._mati_hw()
                    count += 1
                    if n is not None and count >= n:
                        break
                    if evt.wait(off_time):
                        break
                self._mati_hw()

            self._thread = threading.Thread(target=_run, daemon=True)
            self._thread.start()


class AlertManager:
    def __init__(self):
        self.led_hijau = LED(PIN_LED_HIJAU)
        self.led_kuning = LED(PIN_LED_KUNING)
        self.led_merah = LED(PIN_LED_MERAH)
        self.buzzer = PassiveBuzzer(PIN_BUZZER, default_freq=2000)
        self.status_terakhir = "AMAN"
        self.waktu_alert_bahaya = 0.0
        self.waktu_alert_waspada = 0.0
        self._state_getter = None
        if not TELEGRAM_AKTIF:
            print("[Telegram] BOT_TOKEN/CHAT_ID belum diisi, notifikasi dimatikan.", flush=True)

    def terapkan_output(self, status):
        """Dipanggil HANYA saat status berubah (lihat main.py)."""
        self.led_hijau.value = (status == "AMAN")
        self.led_kuning.value = (status == "WASPADA")
        self.led_merah.value = (status == "BAHAYA")

        if status == "AMAN":
            self.buzzer.off()
        elif status == "WASPADA":
            self.buzzer.beep(on_time=0.25, off_time=1.0, freq=2000)
        else:  # BAHAYA
            self.buzzer.on(freq=2300)

    def _kirim_ke(self, chat_id, teks):
        if not TELEGRAM_AKTIF:
            return
        try:
            requests.post(
                f"{API_BASE}/sendMessage",
                data={"chat_id": chat_id, "text": teks},
                timeout=10,
            )
        except requests.RequestException as e:
            print(f"[Telegram] Gagal kirim ke {chat_id}: {e}", flush=True)

    def _kirim_telegram(self, teks):
        for cid in TARGET_CHAT_IDS:
            self._kirim_ke(cid, teks)

    def kirim_di_latar(self, teks):
        threading.Thread(target=self._kirim_telegram, args=(teks,), daemon=True).start()

    def mulai_bot_perintah(self, state_getter):
        """Jalankan thread long-polling agar bot bisa membalas /status, /tes, /id, /help."""
        if not TELEGRAM_AKTIF:
            return
        self._state_getter = state_getter
        threading.Thread(target=self._loop_perintah, daemon=True).start()

    def _loop_perintah(self):
        try:
            requests.post(
                f"{API_BASE}/setMyCommands",
                json={"commands": [
                    {"command": "status", "description": "Cek tinggi air & status live"},
                    {"command": "tes", "description": "Tes bunyi buzzer pasif 2x"},
                    {"command": "id", "description": "Lihat Chat ID ini"},
                    {"command": "help", "description": "Daftar perintah bot"},
                ]},
                timeout=10,
            )
        except requests.RequestException:
            pass

        offset = None
        print("[Telegram] Listener perintah (/status, /tes, /id, /help) AKTIF.", flush=True)
        while True:
            try:
                r = requests.get(
                    f"{API_BASE}/getUpdates",
                    params={"offset": offset, "timeout": 25},
                    timeout=35,
                )
                for upd in r.json().get("result", []):
                    offset = upd["update_id"] + 1
                    msg = upd.get("message") or {}
                    teks = (msg.get("text") or "").strip()
                    cid = (msg.get("chat") or {}).get("id")
                    if not cid or not teks.startswith("/"):
                        continue
                    cmd = teks.split()[0].split("@")[0].lower()
                    if cmd == "/status":
                        st = self._state_getter() if self._state_getter else {}
                        balas = (
                            f"STATUS MONITOR BANJIR\n"
                            f"Status     : {st.get('status', '-')}\n"
                            f"Tinggi air : {st.get('tinggi_cm', 0):.1f} cm\n"
                            f"Jarak      : {st.get('jarak_cm', 0):.1f} cm\n"
                            f"Update     : {st.get('waktu', '-')}"
                        )
                        self._kirim_ke(cid, balas)
                    elif cmd == "/tes":
                        st = self._state_getter() if self._state_getter else {}
                        self.tes_buzzer(st.get("status", "AMAN"))
                        self._kirim_ke(cid, f"Buzzer (GPIO {PIN_BUZZER}) diuji (2x bip)!")
                    elif cmd == "/id":
                        self._kirim_ke(cid, f"Chat ID ini: {cid}")
                    elif cmd in ("/start", "/help"):
                        self._kirim_ke(
                            cid,
                            "Perintah Monitor Banjir (Kelompok 3):\n"
                            "/status - Cek tinggi air & status live\n"
                            "/tes - Tes bunyi buzzer pasif\n"
                            "/id - Lihat Chat ID\n"
                            "/help - Bantuan",
                        )
            except Exception as e:
                print(f"[Telegram] Polling error: {e}", flush=True)
                time.sleep(5)

    def proses_notifikasi(self, status_baru, tinggi_cm, simpan_alert_fn):
        naik = LEVEL_ORDER[status_baru] > LEVEL_ORDER[self.status_terakhir]
        sekarang = time.time()

        if (naik and status_baru == "WASPADA"
                and sekarang - self.waktu_alert_waspada >= JEDA_ALERT_WASPADA_DTK):
            self.waktu_alert_waspada = sekarang
            pesan = f"⚠️ WASPADA BANJIR! Ketinggian air mencapai {tinggi_cm:.1f} cm."
            simpan_alert_fn(status_baru, pesan)
            self.kirim_di_latar(pesan)
        elif status_baru == "BAHAYA" and (
            naik or sekarang - self.waktu_alert_bahaya >= JEDA_ALERT_BAHAYA_DTK
        ):
            self.waktu_alert_bahaya = sekarang
            pesan = f"🚨 BAHAYA BANJIR! Ketinggian air {tinggi_cm:.1f} cm. Segera cek lokasi!"
            simpan_alert_fn(status_baru, pesan)
            self.kirim_di_latar(pesan)

        self.status_terakhir = status_baru

    def tes_buzzer(self, status_sekarang="AMAN"):
        """Bip 2x (2000 Hz) lalu kembalikan output sesuai status sekarang."""
        def _jalan():
            self.buzzer.beep(on_time=0.35, off_time=0.2, freq=2000, n=2)
            time.sleep(1.2)
            self.terapkan_output(status_sekarang)
        threading.Thread(target=_jalan, daemon=True).start()

    def matikan_semua(self):
        self.led_hijau.off()
        self.led_kuning.off()
        self.led_merah.off()
        self.buzzer.off()
