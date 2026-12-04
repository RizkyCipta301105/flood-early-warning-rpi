# Uji layar TFT ST7789 (SPI) pakai luma.lcd + Pillow
from time import sleep

from luma.core.interface.serial import spi
from luma.core.render import canvas
from luma.lcd.device import st7789

from config import PIN_TFT_DC, PIN_TFT_RST, TFT_HEIGHT, TFT_WIDTH

serial = spi(port=0, device=0, gpio_DC=PIN_TFT_DC, gpio_RST=PIN_TFT_RST, bus_speed_hz=40000000)
device = st7789(serial, width=TFT_WIDTH, height=TFT_HEIGHT, rotate=0)

with canvas(device) as draw:
    draw.rectangle((0, 0, TFT_WIDTH, 60), fill="#0f4c75")
    draw.text((20, 20), "FLOOD MONITOR OK!", fill="white")
    draw.text((20, 95), "Layar TFT ST7789", fill="#22c55e")
    draw.text((20, 125), "Siap digunakan.", fill="white")

print("Cek layar TFT selama 5 detik...")
sleep(5)
