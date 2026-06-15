"""Generate app icon — run once: python assets/make_icon.py"""
import os
from pathlib import Path

def make_icon(output_path=None):
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("Pillow not installed — skipping icon.")
        return

    if output_path is None:
        output_path = str(Path(__file__).parent / "icon.ico")

    sizes = [16, 32, 48, 64, 128, 256]
    images = []
    for size in sizes:
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        m = size // 10
        # Background: violet circle
        draw.ellipse([m, m, size-m, size-m], fill=(124, 77, 255, 255))
        # Film clapper icon (simple rectangle)
        cx, cy = size//2, size//2
        w = size // 4
        h = size // 3
        # Body
        draw.rounded_rectangle([cx-w, cy-h//2, cx+w, cy+h], radius=size//12,
                                fill=(255,255,255,230))
        # Clapper top
        draw.rectangle([cx-w, cy-h//2-size//8, cx+w, cy-h//2], fill=(255,255,255,180))
        # Stripes
        step = (2*w)//4
        for i in range(4):
            x = cx - w + i*step
            draw.rectangle([x, cy-h//2-size//8, x+step//2, cy-h//2],
                           fill=(30,30,30,200))
        images.append(img)

    images[0].save(output_path, format="ICO",
                   sizes=[(s,s) for s in sizes],
                   append_images=images[1:])
    print(f"Icon saved: {output_path}")

if __name__ == "__main__":
    make_icon()
