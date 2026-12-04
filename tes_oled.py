# Uji layar OLED 128x64 I2C (SSD1306 / SH1106) pakai luma.oled
# Sebelumnya: aktifkan I2C & cek alamat -> i2cdetect -y 1 (biasanya 3c)
from time import sleep

from luma.core.interface.serial import i2c
from luma.core.render import canvas
from luma.oled.device import sh1106, ssd1306

import config

DRIVER = getattr(config, "OLED_DRIVER", "ssd1306")
ALAMAT = getattr(config, "OLED_I2C_ADDRESS", 0x3C)

serial = i2c(port=1, address=ALAMAT)
device = (sh1106 if DRIVER == "sh1106" else ssd1306)(serial, width=128, height=64)

with canvas(device) as draw:
    draw.rectangle((0, 0, 127, 63), outline="white")
    draw.text((10, 10), "FLOOD MONITOR OK!", fill="white")
    draw.text((10, 30), f"OLED {DRIVER.upper()}", fill="white")
    draw.text((10, 45), f"Alamat {hex(ALAMAT)}", fill="white")

print("Cek layar OLED selama 5 detik...")
sleep(5)
