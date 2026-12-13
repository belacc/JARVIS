from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)
SIZE = 512

image = Image.new("RGBA", (SIZE, SIZE), (9, 15, 32, 255))
draw = ImageDraw.Draw(image)

# Deep blue radial-style backdrop and luminous orbital mark.
for radius in range(230, 0, -1):
    color = (int(12 + 12 * (1 - radius / 230)),
             int(22 + 25 * (1 - radius / 230)),
             int(48 + 45 * (1 - radius / 230)), 255)
    draw.ellipse((256-radius, 256-radius, 256+radius, 256+radius), fill=color)

glow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
gd.ellipse((96, 96, 416, 416), outline=(67, 132, 255, 110), width=20)
glow = glow.filter(ImageFilter.GaussianBlur(22))
image = Image.alpha_composite(image, glow)
draw = ImageDraw.Draw(image)
draw.ellipse((104, 104, 408, 408), outline=(111, 157, 255, 255), width=12)
draw.ellipse((138, 138, 374, 374), outline=(54, 82, 140, 255), width=3)
draw.arc((127, 127, 385, 385), 205, 335, fill=(70, 224, 220, 255), width=9)

# Stylized J integrated with a small luminous core.
draw.line((294, 174, 294, 303), fill=(241, 246, 255, 255), width=27)
draw.arc((198, 252, 307, 348), 2, 180, fill=(241, 246, 255, 255), width=27)
draw.ellipse((276, 175, 312, 211), fill=(79, 224, 215, 255))
draw.ellipse((237, 288, 255, 306), fill=(108, 140, 255, 255))

image.save(ASSETS / "jarvis-icon.png", optimize=True)
image.save(ASSETS / "jarvis.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
