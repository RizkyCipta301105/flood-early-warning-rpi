#!/usr/bin/env python3
"""Diagnostik Buzzer 2-Kaki: uji Mode Pasif (PWM) & Aktif (DC) di kandidat pin GPIO."""
from time import sleep
from gpiozero import LED, PWMOutputDevice
import config

# Daftar kandidat pin yang aman diuji (tidak dipakai sensor/LED/OLED)
KANDIDAT_PIN = [
    (config.PIN_BUZZER, f"PIN_BUZZER di config.py saat ini (GPIO {config.PIN_BUZZER})"),
    (18, "GPIO 18 (Pin Fisik 12 - baris kanan ke-6 dari atas)"),
    (12, "GPIO 12 (Pin Fisik 32 - baris kanan ke-16 dari atas)"),
    (16, "GPIO 16 (Pin Fisik 36 - baris kanan ke-18 dari atas)"),
]

# Hilangkan duplikat dengan tetap menjaga urutan
diuji = []
seen = set()
for bcm, label in KANDIDAT_PIN:
    if bcm not in seen:
        seen.add(bcm)
        diuji.append((bcm, label))

print("=== TES DIAGNOSTIK BUZZER 2-KAKI ===")
print("Pastikan flood-monitor sudah distop dulu: sudo systemctl stop flood-monitor\n")

for bcm, label in diuji:
    print(f"--> Menguji {label}")
    try:
        # 1. Uji sebagai Buzzer Pasif (PWM 2000 Hz)
        print("    [1/2] Mode PASIF (PWM 2000 Hz) - dengarkan 2x bip...")
        pwm = PWMOutputDevice(bcm, initial_value=0, frequency=2000)
        for _ in range(2):
            pwm.value = 0.5
            sleep(0.35)
            pwm.value = 0
            sleep(0.2)
        pwm.close()
        sleep(0.3)

        # 2. Uji sebagai Buzzer Aktif (DC HIGH 3.3V)
        print("    [2/2] Mode AKTIF (DC 3.3V)     - dengarkan 2x bip...")
        dc = LED(bcm)
        for _ in range(2):
            dc.on()
            sleep(0.35)
            dc.off()
            sleep(0.2)
        dc.close()
    except Exception as e:
        print(f"    [GAGAL] Pin sibuk / error: {e}")
    print()
    sleep(0.4)

print("Selesai! Catat di GPIO berapa dan mode apa (PASIF/AKTIF) buzzer berbunyi.")
