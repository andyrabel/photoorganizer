"""Draw the app icon (same design as the browser tab icon) as a Windows .ico."""
import sys
from PIL import Image, ImageDraw

S = 256
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
u = S / 16  # the favicon is drawn on a 16x16 grid
d.rounded_rectangle([1 * u, 3 * u, 15 * u, 14 * u], radius=2 * u, fill="#4a7fc1")
d.rounded_rectangle([5 * u, 1.6 * u, 11 * u, 4 * u], radius=0.8 * u, fill="#4a7fc1")
d.ellipse([5 * u, 5.5 * u, 11 * u, 11.5 * u], fill="white")
d.ellipse([6.4 * u, 6.9 * u, 9.6 * u, 10.1 * u], fill="#2f5f9e")
img.save(sys.argv[1], sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
