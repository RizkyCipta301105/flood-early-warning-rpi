from statistics import median
from time import sleep

from gpiozero import DistanceSensor

from config import PIN_ECHO, PIN_TRIG


class WaterSensor:
    def __init__(self):
        self.sensor = DistanceSensor(echo=PIN_ECHO, trigger=PIN_TRIG, max_distance=2.0)

    def baca(self, tinggi_sensor_cm, jumlah_sampel=5):
        """Ambil median dari 5 sampel agar angka stabil dan tidak loncat."""
        sampel = []
        for _ in range(jumlah_sampel):
            sampel.append(self.sensor.distance * 100.0)  # meter -> cm
            sleep(0.05)

        jarak = round(median(sampel), 1)
        tinggi_air = round(max(0.0, tinggi_sensor_cm - jarak), 1)
        return jarak, tinggi_air
