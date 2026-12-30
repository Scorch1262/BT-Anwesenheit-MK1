"""Erzeugt icon.png / icon.ico / icon.icns (Haus mit Funkwellen, Amber/Teal)."""

import os

from PIL import Image, ImageDraw

N = 1024
img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle([40, 40, N - 40, N - 40], radius=200, fill="#0b0e11", outline="#33414d", width=16)
d.line([(190, 500), (512, 220), (834, 500)], fill="#f5a524", width=60, joint="curve")
d.line([(270, 450), (270, 810), (754, 810), (754, 450)], fill="#f5a524", width=60, joint="curve")
d.ellipse([472, 660, 552, 740], fill="#2dd4bf")
for r in (130, 230):
    d.arc([512 - r, 700 - r, 512 + r, 700 + r], 225, 315, fill="#2dd4bf", width=48)

wurzel = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
img.save(os.path.join(wurzel, "icon.png"))
img.save(os.path.join(wurzel, "icon.ico"), sizes=[(s, s) for s in (16, 32, 48, 64, 128, 256)])
img.save(os.path.join(wurzel, "icon.icns"))
