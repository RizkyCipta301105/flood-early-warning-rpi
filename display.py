from datetime import datetime

import config

# Pilih layar di config.py: DISPLAY_TYPE = "oled" (SSD1306/SH1106 I2C),
# "lcd" (LCD 16x2 + modul I2C PCF8574) atau "tft" (ST7789 SPI)
DISPLAY_TYPE = getattr(config, "DISPLAY_TYPE", "oled")
OLED_DRIVER = getattr(config, "OLED_DRIVER", "ssd1306")      # 0.96" = ssd1306, 1.3" biasanya sh1106
OLED_I2C_ADDRESS = getattr(config, "OLED_I2C_ADDRESS", 0x3C)  # cek pakai: i2cdetect -y 1
LCD_I2C_ADDRESS = getattr(config, "LCD_I2C_ADDRESS", 0x27)    # LCD 16x2 I2C: 0x27 atau 0x3F

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

WARNA_STATUS = {
    "AMAN": "#15803d",
    "WASPADA": "#ca8a04",
    "BAHAYA": "#dc2626",
}


class FloodDisplay:
    """Layar lokal (OLED atau TFT). Kalau layar belum terpasang/error, program tetap jalan."""

    COBA_ULANG_DTK = 10  # kalau layar lepas, coba sambung ulang tiap 10 detik

    def __init__(self):
        self.jenis = DISPLAY_TYPE
        self._kedip = False
        self._coba_terakhir = 0.0
        self._sambung()

    def _sambung(self):
        import time
        self._coba_terakhir = time.time()
        self.device = None
        try:
            if self.jenis == "lcd":
                from RPLCD.i2c import CharLCD

                self.device = CharLCD("PCF8574", LCD_I2C_ADDRESS, port=1, cols=16, rows=2)
                self.device.clear()
                self.device.write_string("Flood Monitor")
                print(f"[LAYAR] LCD 16x2 aktif (alamat {hex(LCD_I2C_ADDRESS)}).", flush=True)
                return

            from PIL import ImageFont

            if self.jenis == "tft":
                from luma.core.interface.serial import spi
                from luma.lcd.device import st7789

                serial = spi(port=0, device=0, gpio_DC=config.PIN_TFT_DC, gpio_RST=config.PIN_TFT_RST)
                self.device = st7789(serial, width=config.TFT_WIDTH, height=config.TFT_HEIGHT, rotate=0)
                self.font_lg = ImageFont.truetype(FONT_BOLD, 40)
                self.font_md = ImageFont.truetype(FONT_BOLD, 20)
                self.font_sm = ImageFont.truetype(FONT_REG, 14)
            else:
                from luma.core.interface.serial import i2c
                from luma.oled.device import sh1106, ssd1306

                serial = i2c(port=1, address=OLED_I2C_ADDRESS)
                driver = sh1106 if OLED_DRIVER == "sh1106" else ssd1306
                self.device = driver(serial, width=128, height=64)
                self.font_lg = ImageFont.truetype(FONT_BOLD, 22)
                self.font_md = ImageFont.truetype(FONT_BOLD, 11)
                self.font_sm = ImageFont.truetype(FONT_REG, 10)
            print(f"[LAYAR] {self.jenis.upper()} aktif.", flush=True)
        except Exception as e:
            print(f"[LAYAR] {self.jenis.upper()} tidak aktif ({e}). Program tetap jalan tanpa layar.",
                  flush=True)
            self.device = None

    def update(self, tinggi_cm, jarak_cm, status):
        import time
        if not self.device:
            if time.time() - self._coba_terakhir >= self.COBA_ULANG_DTK:
                self._sambung()
            if not self.device:
                return
        try:
            if self.jenis == "lcd":
                self._update_lcd(tinggi_cm, jarak_cm, status)
            elif self.jenis == "tft":
                self._update_tft(tinggi_cm, jarak_cm, status)
            else:
                self._update_oled(tinggi_cm, jarak_cm, status)
        except Exception as e:
            print(f"[LAYAR] Gagal update: {e}. Coba sambung ulang tiap {self.COBA_ULANG_DTK} dtk.",
                  flush=True)
            self.device = None

    def _persen(self, tinggi_cm):
        return min(1.0, max(0.0, tinggi_cm / max(1.0, config.TINGGI_WADAH_CM)))

    def _update_lcd(self, tinggi_cm, jarak_cm, status):
        """LCD 16x2. Baris 1: status + tinggi air, baris 2: jarak + jam."""
        jam = datetime.now().strftime("%H:%M")
        baris1 = f"{status:<8}{tinggi_cm:5.1f}cm"[:16].ljust(16)
        baris2 = f"Jarak{jarak_cm:5.1f} {jam}"[:16].ljust(16)
        # Saat BAHAYA, backlight berkedip tiap update
        self._kedip = not self._kedip if status == "BAHAYA" else False
        self.device.backlight_enabled = not self._kedip
        self.device.cursor_pos = (0, 0)
        self.device.write_string(baris1)
        self.device.cursor_pos = (1, 0)
        self.device.write_string(baris2)

    def _update_oled(self, tinggi_cm, jarak_cm, status):
        """OLED 128x64 monokrom."""
        from luma.core.render import canvas

        jam = datetime.now().strftime("%H:%M")
        persen = self._persen(tinggi_cm)
        # Saat BAHAYA, header berkedip (dibalik hitam/putih) tiap update
        self._kedip = not self._kedip if status == "BAHAYA" else False
        header_putih = status != "AMAN" and not self._kedip

        with canvas(self.device) as draw:
            # Header status
            if header_putih:
                draw.rectangle((0, 0, 127, 13), fill="white")
                warna_teks = "black"
            else:
                draw.rectangle((0, 0, 127, 13), outline="white")
                warna_teks = "white"
            draw.text((3, 1), f"STATUS: {status}", fill=warna_teks, font=self.font_md)

            # Angka ketinggian air
            draw.text((3, 16), f"{tinggi_cm:.1f} cm", fill="white", font=self.font_lg)

            # Bar level air
            draw.rectangle((3, 42, 124, 50), outline="white")
            lebar = int(119 * persen)
            if lebar > 0:
                draw.rectangle((5, 44, 5 + lebar, 48), fill="white")

            # Info jarak & jam
            draw.text((3, 53), f"Jarak {jarak_cm:.1f}cm  {jam}", fill="white", font=self.font_sm)

    def _update_tft(self, tinggi_cm, jarak_cm, status):
        """TFT ST7789 berwarna."""
        from luma.core.render import canvas

        w, h = config.TFT_WIDTH, config.TFT_HEIGHT
        bg = WARNA_STATUS.get(status, "#0f4c75")
        persen = self._persen(tinggi_cm)
        jam = datetime.now().strftime("%H:%M:%S")

        with canvas(self.device) as draw:
            draw.rectangle((0, 0, w, 54), fill=bg)
            draw.text((14, 15), f"STATUS: {status}", fill="white", font=self.font_md)
            draw.text((14, 72), "Ketinggian Air:", fill="#cbd5e1", font=self.font_sm)
            draw.text((14, 94), f"{tinggi_cm:.1f} cm", fill="white", font=self.font_lg)
            bx, by, bw, bh = 14, 158, w - 28, 24
            draw.rectangle((bx, by, bx + bw, by + bh), outline="#64748b", width=2)
            fill_w = int((bw - 4) * persen)
            if fill_w > 0:
                draw.rectangle((bx + 2, by + 2, bx + 2 + fill_w, by + bh - 2), fill=bg)
            draw.text((14, 198), f"Jarak: {jarak_cm:.1f} cm | {jam}", fill="#94a3b8", font=self.font_sm)
