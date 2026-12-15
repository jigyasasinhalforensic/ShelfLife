from pathlib import Path
from PIL import Image, ImageDraw

ASSETS_DIR = Path("assets")
ASSETS_DIR.mkdir(exist_ok=True)
ICO_PATH = ASSETS_DIR / "shelflife.ico"

SIZE = 256
img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)

# Draw rounded square background with vertical indigo-to-violet gradient
radius = 56
for y in range(SIZE):
    t = y / (SIZE - 1)
    r = int(79 * (1 - t) + 124 * t)   # #4F46E5 -> #7C3AED
    g = int(70 * (1 - t) + 58 * t)
    b = int(229 * (1 - t) + 237 * t)
    draw.line([(0, y), (SIZE, y)], fill=(r, g, b, 255))

# Apply rounded-rectangle alpha mask
mask = Image.new("L", (SIZE, SIZE), 0)
mask_draw = ImageDraw.Draw(mask)
mask_draw.rounded_rectangle([(8, 8), (SIZE - 8, SIZE - 8)], radius=radius, fill=255)
img.putalpha(mask)

# Draw white shield outline & inner fill
shield_pts = [
    (128, 44),   # top center
    (194, 72),   # top right
    (194, 130),  # mid right
    (174, 178),  # lower right
    (128, 212),  # bottom tip
    (82, 178),   # lower left
    (62, 130),   # mid left
    (62, 72),    # top left
]
draw.polygon(shield_pts, fill=(255, 255, 255, 38), outline=(255, 255, 255, 255))
# Thicker crisp shield border
for i in range(len(shield_pts)):
    p1 = shield_pts[i]
    p2 = shield_pts[(i + 1) % len(shield_pts)]
    draw.line([p1, p2], fill=(255, 255, 255, 255), width=11)
    draw.ellipse([p1[0] - 5, p1[1] - 5, p1[0] + 5, p1[1] + 5], fill=(255, 255, 255, 255))

# Draw crisp white checkmark inside the shield
check_pts = [(98, 130), (120, 152), (162, 106)]
draw.line(check_pts, fill=(255, 255, 255, 255), width=14, joint="curve")
for pt in check_pts:
    draw.ellipse([pt[0] - 7, pt[1] - 7, pt[0] + 7, pt[1] + 7], fill=(255, 255, 255, 255))

# Save multi-resolution Windows .ico
img.save(
    ICO_PATH,
    format="ICO",
    sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)],
)
print(f"Custom icon saved to {ICO_PATH}")