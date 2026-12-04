# ============================================================
# KONFIGURASI SISTEM PERINGATAN DINI BANJIR - Raspberry Pi 4
# Salin file ini jadi config.py lalu isi BOT_TOKEN & CHAT_ID / CHAT_IDS.
# config.py TIDAK ikut di-push ke GitHub (ada di .gitignore).
# ============================================================
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 1. Kalibrasi wadah & ambang batas (satuan cm)
#    CATATAN: nilai ini hanya dipakai saat database pertama kali dibuat.
#    Setelah itu ubah lewat halaman /settings (atau hapus flood_data.db).
TINGGI_SENSOR_CM = 25.0   # Jarak ujung sensor ke dasar wadah (ukur pakai penggaris)
TINGGI_WADAH_CM = 20.0    # Tinggi maksimum air di wadah (untuk bar di TFT)

BATAS_WASPADA_CM = 8.0    # >= 8 cm  -> WASPADA
BATAS_BAHAYA_CM = 14.0    # > 14 cm  -> BAHAYA
HYSTERESIS_CM = 1.0       # Kembali AMAN di < 7 cm, kembali WASPADA di < 13 cm

# 2. Pin GPIO (penomoran BCM, bukan nomor fisik)
PIN_TRIG = 23        # Pin fisik 16
PIN_ECHO = 24        # Pin fisik 18 (WAJIB lewat pembagi tegangan 1k/2k)
PIN_LED_HIJAU = 5    # Pin fisik 29
PIN_LED_KUNING = 6   # Pin fisik 31
PIN_LED_MERAH = 19   # Pin fisik 35
PIN_BUZZER = 16      # Pin fisik 36
BUZZER_PASIF = True  # True = Buzzer Pasif (PWM 2000Hz), False = Buzzer Aktif (DC)
PIN_TFT_DC = 25      # Pin fisik 22
PIN_TFT_RST = 27     # Pin fisik 13
TFT_WIDTH = 240      # Sesuaikan layar ST7789 kamu (240x240 / 240x320)
TFT_HEIGHT = 240

# 3. Bot Telegram (lihat README bagian Konfigurasi)
BOT_TOKEN = "ISI_TOKEN_DARI_BOTFATHER"
CHAT_ID = 0                  # Chat ID akun/grup penerima notifikasi

# 4. Interval & database
INTERVAL_BACA_DTK = 2          # Baca sensor tiap 2 detik
INTERVAL_SIMPAN_DB_DTK = 10    # Simpan riwayat tiap 10 detik (atau saat status berubah)
JEDA_ALERT_BAHAYA_DTK = 30     # Ulangi notifikasi BAHAYA tiap 30 detik
DB_PATH = os.path.join(BASE_DIR, "flood_data.db")

# 5. Web dashboard (Flask)
WEB_HOST = "0.0.0.0"
WEB_PORT = 5000

# 6. Layar lokal: "oled" (SSD1306/SH1106 I2C), "lcd" (LCD 16x2 I2C) atau "tft" (ST7789 SPI)
DISPLAY_TYPE = "oled"
OLED_DRIVER = "sh1106"       # 0.96" biasanya ssd1306, 1.3" biasanya sh1106
OLED_I2C_ADDRESS = 0x3C      # cek pakai: i2cdetect -y 1

# 7. Jeda notifikasi WASPADA (detik), biar HP tidak kebanjiran notif
JEDA_ALERT_WASPADA_DTK = 15

CHAT_IDS = []                # Opsional: banyak penerima, mis. [123456789, -1001234567890]
