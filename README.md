# Flood Early Warning System — Raspberry Pi 4

Sistem peringatan dini banjir berbasis IoT. Sensor ultrasonik HC-SR04 mengukur ketinggian air, Raspberry Pi 4 menentukan status **AMAN / WASPADA / BAHAYA**, lalu memberi peringatan lewat LED, buzzer, layar OLED, dashboard web, dan bot Telegram.

Project mata kuliah **Teori IoT**, D4 Teknologi Rekayasa Internet, Politeknik Elektronika Negeri Surabaya (PENS), 2026.

## Fitur

- Pengukuran tinggi air tiap 2 detik, median dari 5 sampel agar stabil.
- Tiga level status dengan *hysteresis* 1 cm supaya alarm tidak berkedip di garis batas.
- Output lokal: 3 LED status, buzzer (pasif PWM atau aktif DC), layar OLED SH1106/SSD1306 (opsional LCD 16x2 atau TFT ST7789).
- Dashboard web (Flask + Three.js + Chart.js): visualisasi **Digital Twin 3D** (*Banjir nyata* & *Maket alat*), status live, grafik 1 jam / 24 jam / 7 hari, suhu CPU dan RAM Pi, riwayat alert, mode gelap/terang, serta halaman pengaturan ambang.
- Notifikasi Telegram ke satu atau banyak penerima, plus perintah bot (`/status`, `/tes`, `/id`, `/help`).
- Mode simulasi T1/T2/T3 lewat API untuk demo tanpa air.
- Riwayat pengukuran dan alert tersimpan di SQLite.
- Berjalan otomatis saat Pi menyala lewat service systemd.

## Dashboard Web & Visualisasi 3D

Dashboard web dibangun dengan **Flask**, **Three.js** (`OrbitControls`), dan **Chart.js** untuk memantau ketinggian air secara *real-time* dari HP maupun laptop melalui `http://<ip-pi>:5000`.

### Preview Status (AMAN · WASPADA · BAHAYA)

Tampilan visualisasi **Digital Twin 3D**, warna indikator status, *progress bar*, dan efek cuaca berubah otomatis mengikuti ketinggian air dari sensor HC-SR04:

#### 1. Status AMAN (`< 8 cm`)
Langit cerah, air biru tenang berada di dalam saluran kanal, jalanan kering, dan badge status berwarna hijau.

![Dashboard Web 3D — Status AMAN](docs/dashboard-aman.png)

#### 2. Status WASPADA (`8–14 cm`)
Langit mendung disertai hujan gerimis, air kecokelatan mulai meluap ke badan jalan, dan badge status berubah menjadi oranye.

![Dashboard Web 3D — Status WASPADA](docs/dashboard-3d.png)

#### 3. Status BAHAYA (`> 14 cm`)
Hujan deras, genangan banjir tinggi merendam jalan hingga setengah bodi kendaraan, indikator beacon menyala merah, dan badge status berubah menjadi merah.

![Dashboard Web 3D — Status BAHAYA](docs/dashboard-bahaya.png)

### Fitur Dashboard Web

- **Digital Twin 3D Interaktif (Three.js):**
  - Mendukung 2 mode tampilan: **Banjir nyata** (simulasi kanal, jembatan, rumah, kendaraan, dan cuaca dinamis) serta **Maket alat** (visualisasi wadah & sensor ultrasonik).
  - Kamera dapat diputar 360° (*drag*), diperbesar/diperkecil (*scroll zoom*), dan di-reset ke sudut awal.
  - Ketinggian permukaan air virtual bergerak *real-time* mengikuti data `/api/latest` tiap 1,5 detik.
- **Panel Status Live & Ambang Kalibrasi:**
  - Menampilkan ketinggian air (`cm`), jarak sensor ke permukaan, persentase kapasitas wadah, waktu pembaruan terakhir, serta status koneksi `Live`.
  - Menampilkan parameter kalibrasi aktif dari SQLite (`Tinggi sensor`, `Batas waspada`, `Batas bahaya`).
- **Monitoring Sistem Raspberry Pi:**
  - Memantau suhu CPU (`°C`), penggunaan memori RAM (`%`), dan durasi aktif layanan (*uptime* systemd).
- **Grafik Tren Ketinggian Air (Chart.js):**
  - Visualisasi histori pembacaan sensor dengan pilihan rentang waktu **1 jam**, **24 jam**, dan **7 hari**.
- **Riwayat Peringatan (Alert Log):**
  - Mencatat otomatis setiap perubahan status peringatan lengkap dengan waktu, badge status, dan keterangan.
- **Halaman Pengaturan (`/settings`) & Tema Gelap/Terang:**
  - Mengubah tinggi sensor dan ambang batas waspada/bahaya langsung dari browser (dengan validasi `0 < Waspada < Bahaya < Tinggi Sensor`) serta tombol **Tes Buzzer**.
  - Mendukung pergantian tema **Light / Dark mode** yang tersimpan otomatis di browser.

## Arsitektur

```mermaid
flowchart LR
    S[HC-SR04<br/>ukur jarak] --> P[Raspberry Pi 4<br/>main.py]
    P --> ST{Status}
    ST -->|AMAN / WASPADA / BAHAYA| L[LED + Buzzer]
    P --> O[OLED]
    P --> DB[(SQLite)]
    P --> W[Dashboard web<br/>Flask :5000]
    P --> T[Bot Telegram]
    W --> U[HP / Laptop]
    T --> U
```

Alur kerja tiap siklus (±2 detik):

1. HC-SR04 mengukur jarak sensor ke permukaan air (median 5 sampel).
2. Tinggi air = tinggi sensor dari dasar wadah − jarak.
3. Status ditentukan dari ambang batas dan hysteresis.
4. LED, buzzer, dan OLED diperbarui saat status berubah.
5. Data disimpan ke SQLite (tiap 10 detik atau saat status berubah).
6. Notifikasi Telegram dikirim saat status naik ke WASPADA atau BAHAYA.

## Logika status

Nilai default (bisa diubah di halaman `/settings`):

| Status | Tinggi air | LED | Buzzer | Telegram |
|---|---|---|---|---|
| AMAN | < 8 cm | Hijau | Mati | – |
| WASPADA | 8–14 cm | Kuning | Bip putus-putus | Saat naik, jeda min. 15 detik |
| BAHAYA | > 14 cm | Merah | Bunyi terus | Saat naik, diulang tiap 30 detik |

Hysteresis 1 cm: status turun dari BAHAYA hanya di bawah 13 cm, dan dari WASPADA di bawah 7 cm.

## Komponen

| Komponen | Jumlah | Fungsi |
|---|---|---|
| Raspberry Pi 4 | 1 | Pusat kendali dan web server |
| Sensor ultrasonik HC-SR04 | 1 | Mengukur jarak ke permukaan air |
| Resistor 1 kΩ + 2 kΩ | 1 set | Pembagi tegangan pin ECHO (5V → ±3,3V) |
| LED hijau, kuning, merah + resistor 220 Ω | 3 | Indikator status |
| Buzzer (pasif atau aktif) | 1 | Alarm suara |
| OLED SH1106 1,3" I2C | 1 | Tampilan lokal |
| Breadboard + kabel jumper | 1 set | Perakitan |

## Wiring

![Diagram wiring breadboard ke header GPIO Raspberry Pi 4](docs/wiring.svg)

Posisikan Pi dengan header GPIO di atas dan port USB/LAN di kanan, seperti di diagram. Baris atas berisi pin genap, baris bawah pin ganjil. Komponen di breadboard mengambil 5V dan GND dari rel breadboard (rel +5V dari Pin 2, rel GND dari Pin 34), sedangkan OLED dicolok langsung ke header.

Nomor pin fisik pada header 40-pin. Kode memakai nomor GPIO (BCM).

| Perangkat | Pin perangkat | Pin fisik | GPIO |
|---|---|---|---|
| HC-SR04 | VCC | 2 (5V) | – |
| HC-SR04 | TRIG | 16 | GPIO23 |
| HC-SR04 | ECHO (lewat pembagi 1k/2k) | 18 | GPIO24 |
| HC-SR04 | GND | jalur GND | – |
| OLED | VCC | 1 (3,3V) | – |
| OLED | SDA | 3 | GPIO2 (I2C) |
| OLED | SCL | 5 | GPIO3 (I2C) |
| OLED | GND | 9 | – |
| LED hijau | anoda (+) via resistor | 29 | GPIO5 |
| LED kuning | anoda (+) via resistor | 31 | GPIO6 |
| LED merah | anoda (+) via resistor | 35 | GPIO19 |
| Buzzer | (+) | 36 | GPIO16 |
| Jalur GND breadboard | – | 34 | – |

> **Penting:** pin ECHO HC-SR04 mengeluarkan 5V, sedangkan GPIO Raspberry Pi hanya tahan 3,3V. Selalu pakai pembagi tegangan (1 kΩ dari ECHO ke titik tengah, 2 kΩ dari titik tengah ke GND, titik tengah ke Pin 18).

## Struktur folder

```
.
├── main.py                 # Loop utama: sensor → status → output → database → notifikasi
├── config.example.py       # Template konfigurasi (salin jadi config.py)
├── sensor.py               # Pembacaan HC-SR04 (median 5 sampel)
├── alert.py                # Status + hysteresis, LED, buzzer, bot Telegram
├── display.py              # OLED / LCD 16x2 / TFT, dengan sambung ulang otomatis
├── database.py             # SQLite: readings, alerts, settings
├── app.py                  # Flask: dashboard, REST API, mode simulasi
├── templates/              # index.html (dashboard), settings.html
├── static/
├── cek_chat_id.py          # Cari Chat ID Telegram
├── tes_output.py           # Uji LED + buzzer
├── tes_buzzer.py           # Diagnostik buzzer pasif/aktif
├── tes_sensor.py           # Uji HC-SR04
├── tes_oled.py             # Uji OLED
├── tes_tft.py              # Uji TFT ST7789 (opsional)
└── flood-monitor.service   # Service systemd
```

## Instalasi

Diuji di Raspberry Pi OS (64-bit) pada Raspberry Pi 4.

```bash
# 1. Aktifkan I2C (OLED) dan SPI (opsional, untuk TFT)
sudo raspi-config nonint do_i2c 0
sudo raspi-config nonint do_spi 0

# 2. Library sistem
sudo apt update
sudo apt install -y python3-gpiozero python3-lgpio python3-flask python3-requests \
  python3-psutil python3-pil python3-spidev python3-pip i2c-tools sqlite3 fonts-dejavu

# 3. Library layar
pip3 install --break-system-packages luma.oled luma.lcd

# 4. Ambil kode
git clone https://github.com/RizkyCipta301105/flood-early-warning-rpi.git ~/flood-monitor
cd ~/flood-monitor
```

## Konfigurasi

```bash
cp config.example.py config.py
nano config.py
```

1. Buat bot di Telegram lewat **@BotFather** (`/newbot`), salin token-nya ke `BOT_TOKEN`.
2. Kirim `/start` ke bot, lalu jalankan `python3 cek_chat_id.py` untuk melihat Chat ID.
3. Isi `CHAT_ID`, atau `CHAT_IDS = [id1, id2]` untuk banyak penerima (Chat ID grup bernilai negatif).
4. Sesuaikan pin, jenis buzzer (`BUZZER_PASIF`), dan jenis layar (`DISPLAY_TYPE`, `OLED_DRIVER`) bila perlu.

`config.py` berisi token bot, jadi file ini masuk `.gitignore` dan **jangan pernah di-push**.

Ambang batas di `config.py` hanya dipakai saat database pertama kali dibuat. Setelah itu ubah lewat halaman `/settings`.

## Menjalankan

Uji komponen satu per satu dulu:

```bash
python3 tes_output.py    # 3 LED + buzzer
python3 tes_sensor.py    # HC-SR04
i2cdetect -y 1           # OLED harus muncul di alamat 3c
python3 tes_oled.py      # tampilan OLED
```

Jalankan sistem:

```bash
python3 main.py
```

Dashboard: `http://<hostname>.local:5000` atau `http://<ip-pi>:5000`.

Jalan otomatis saat boot:

```bash
sudo cp flood-monitor.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now flood-monitor
```

| Perintah | Fungsi |
|---|---|
| `systemctl status flood-monitor` | Cek status |
| `journalctl -u flood-monitor -f` | Log live |
| `sudo systemctl restart flood-monitor` | Restart setelah ubah kode/config |
| `sudo systemctl stop flood-monitor` | Stop (wajib sebelum menjalankan file `tes_*.py`) |

Jalankan `main.py` hanya satu kali. Dua proses sekaligus menyebabkan error `GPIO busy`.

## REST API

| Method | Endpoint | Fungsi |
|---|---|---|
| GET | `/api/latest` | Data live: tinggi air, jarak, status, ambang, info simulasi, suhu CPU, RAM, uptime |
| GET | `/api/history?range=1h\|24h\|7d` | Riwayat pengukuran |
| GET | `/api/alerts` | 25 alert terakhir |
| POST | `/api/settings` | Ubah tinggi sensor dan ambang (`0 < waspada < bahaya < tinggi sensor`) |
| POST | `/api/test-buzzer` | Bunyikan buzzer 2x |
| POST | `/api/simulasi` | `{"mode": "T1" \| "T2" \| "T3" \| "REAL"}` |

## Mode simulasi

Untuk demo tanpa air, mode simulasi (lewat API) menggerakkan tinggi air perlahan ke target:

```bash
curl -X POST http://<ip-pi>:5000/api/simulasi -H "Content-Type: application/json" -d '{"mode":"T3"}'
```

| Preset | Target (ambang default) | Status |
|---|---|---|
| T1 | 3,2 cm | AMAN |
| T2 | 11,0 cm | WASPADA |
| T3 | 18,0 cm | BAHAYA |

Kirim `{"mode": "REAL"}` untuk kembali membaca sensor asli. Notifikasi Telegram baru dikirim setelah target tercapai.

## Bot Telegram

| Perintah | Fungsi |
|---|---|
| `/status` | Tinggi air dan status saat ini |
| `/tes` | Tes bunyi buzzer |
| `/id` | Lihat Chat ID |
| `/help` | Daftar perintah |

## Troubleshooting

| Masalah | Solusi |
|---|---|
| `lgpio.error: 'GPIO busy'` | Ada `main.py` lain yang masih jalan. `pkill -f main.py` atau stop service-nya dulu. |
| OLED tidak muncul di `i2cdetect` | Cek kabel SDA (Pin 3) dan SCL (Pin 5) di baris bawah header, VCC ke Pin 1. Program menyambung ulang OLED otomatis tiap 10 detik. |
| Layar OLED acak | Ganti `OLED_DRIVER` ke `sh1106` (OLED 1,3") atau `ssd1306` (OLED 0,96"). |
| Buzzer tidak bunyi | Jalankan `python3 tes_buzzer.py` untuk mencari pin dan mode yang benar, lalu sesuaikan `PIN_BUZZER` dan `BUZZER_PASIF`. |
| Angka sensor 0 atau melompat | Cek TRIG/ECHO dan pembagi tegangan; pakai wadah yang cukup lebar (≥ 15 cm) agar gelombang tidak memantul dari dinding. |

## Pengembangan berikutnya

- Sensor tahan air JSN-SR04T untuk pemakaian di luar ruangan.
- Float switch sebagai sensor cadangan.
- Akses dashboard dari internet lewat Cloudflare Tunnel, dengan halaman pengaturan dilindungi login.
- Banyak titik pantau yang mengirim data lewat MQTT.

## Tim

Kelompok 3 · Mata Kuliah Teori IoT · D4 Teknologi Rekayasa Internet, PENS

- Muhammad Rizky Cipta Saputra ([@RizkyCipta301105](https://github.com/RizkyCipta301105))
- Muhammad Abid Muhtarom ([@flowiee02](https://github.com/flowiee02))
- Muhammad Farrel Setiawan ([@Zwannn](https://github.com/Zwannn))

<!-- Anggota lain: tambahkan namamu di bawah baris ini, ikuti CONTRIBUTING.md -->

Mau ikut berkontribusi? Baca [CONTRIBUTING.md](CONTRIBUTING.md).

## Lisensi

[MIT](LICENSE) © 2026 Muhammad Rizky Cipta Saputra
