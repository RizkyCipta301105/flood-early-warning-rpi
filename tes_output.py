# Uji 3 LED (Hijau, Kuning, Merah) dan buzzer
from time import sleep

from gpiozero import LED

from alert import PassiveBuzzer
from config import PIN_BUZZER, PIN_LED_HIJAU, PIN_LED_KUNING, PIN_LED_MERAH

led_hijau = LED(PIN_LED_HIJAU)
led_kuning = LED(PIN_LED_KUNING)
led_merah = LED(PIN_LED_MERAH)
buzzer = PassiveBuzzer(PIN_BUZZER)

for nama, led in [("Hijau", led_hijau), ("Kuning", led_kuning), ("Merah", led_merah)]:
    print("Tes LED", nama)
    led.on()
    sleep(0.8)
    led.off()
    sleep(0.3)

print("Tes Buzzer (3x bip)")
for _ in range(3):
    buzzer.on()
    sleep(0.25)
    buzzer.off()
    sleep(0.25)

print("Selesai! Pastikan 3 LED menyala bergantian dan buzzer berbunyi.")
