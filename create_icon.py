"""Generate icon for 减减防休眠."""
from PIL import Image, ImageDraw, ImageFont
import os

SIZE = 256
img = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)

# Background circle - green theme (active/safe)
draw.ellipse([16, 16, SIZE-16, SIZE-16], fill='#27ae60', outline='#1e8449', width=4)

# Draw a mouse shape
mx, my = SIZE//2, SIZE//2 - 10
# Mouse body
draw.rounded_rectangle([mx-35, my-45, mx+35, my+30], radius=20, fill='white', outline='#1a5276', width=3)
# Mouse scroll wheel
draw.ellipse([mx-8, my-25, mx+8, my-5], fill='#1a5276')
# Mouse line (cable)
draw.line([mx, my-45, mx, my-65], fill='#1a5276', width=3)

# Motion lines (to show movement)
for i, (dx, alpha) in enumerate([(20, 180), (30, 120), (40, 60)]):
    draw.line([mx+35+5, my-10+i*8-dx//4, mx+35+5+dx, my-10+i*8-dx//4], fill=(255,255,255,alpha), width=2)

# Arrow indicating "no sleep"
# Cross out a moon/sleep icon at bottom-right
sx, sy = SIZE-65, SIZE-65
draw.arc([sx, sy, sx+35, sy+35], 200, 340, fill='white', width=3)
# Slash through it
draw.line([sx+5, sy+5, sx+30, sy+30], fill='#e74c3c', width=4)

icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'icon.ico')
img.save(icon_path, format='ICO', sizes=[(256,256),(128,128),(64,64),(48,48),(32,32),(16,16)])
print(f"Icon saved: {icon_path}")
