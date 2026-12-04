# Uji sensor ultrasonik HC-SR04 (median dari 5 sampel). Ctrl+C untuk berhenti.
from statistics import median
from time import sleep

from gpiozero import DistanceSensor

from config import PIN_ECHO, PIN_TRIG

sensor = DistanceSensor(echo=PIN_ECHO, trigger=PIN_TRIG, max_distance=2.0)

print("Membaca jarak HC-SR04... Arahkan ke benda datar / permukaan air.")
try:
    while True:
        sampel = []
        for _ in range(5):
            sampel.append(sensor.distance * 100)  # meter -> cm
            sleep(0.06)
        print(f"Jarak: {median(sampel):5.1f} cm  (sampel: {[round(x, 1) for x in sampel]})")
        sleep(1)
except KeyboardInterrupt:
    print("\nPengujian selesai.")
