import numpy as np
from PIL import Image, ImageDraw, ImageFont
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pindou_palette import get_palette

# ---------- color space helpers ----------
def srgb_to_linear(c):
    c = c / 255.0
    return np.where(c <= 0.04045, c/12.92, ((c+0.055)/1.055)**2.4)

def rgb_to_xyz(rgb):
    # rgb: (...,3) in 0-255
    lin = srgb_to_linear(rgb.astype(np.float64))
    M = np.array([
        [0.4124564, 0.3575761, 0.1804375],
        [0.2126729, 0.7151522, 0.0721750],
        [0.0193339, 0.1191920, 0.9503041]
    ])
    xyz = lin @ M.T
    return xyz

def xyz_to_lab(xyz):
    # D65 reference white
    Xn, Yn, Zn = 0.95047, 1.0, 1.08883
    x = xyz[...,0] / Xn
    y = xyz[...,1] / Yn
    z = xyz[...,2] / Zn
    def f(t):
        d = 6.0/29
        return np.where(t > d**3, np.cbrt(t), t/(3*d*d) + 4.0/29)
    fx, fy, fz = f(x), f(y), f(z)
    L = 116*fy - 16
    a = 500*(fx - fy)
    b = 200*(fy - fz)
    return np.stack([L,a,b], axis=-1)

def rgb_to_lab(rgb):
    return xyz_to_lab(rgb_to_xyz(rgb))

def hex_to_rgb(h):
    h = h.lstrip('#')
    return np.array([int(h[0:2],16), int(h[2:4],16), int(h[4:6],16)], dtype=np.float64)

# ---------- palette ----------
palette = get_palette(include_extended=True)  # list of (code, hex)
codes = [c for c,_ in palette]
pal_rgb = np.array([hex_to_rgb(h) for _,h in palette])  # (N,3)
pal_lab = rgb_to_lab(pal_rgb)  # (N,3)

def nearest_palette(lab_points):
    # lab_points: (M,3) -> returns index array (M,)
    d = np.linalg.norm(lab_points[:,None,:] - pal_lab[None,:,:], axis=-1)
    return np.argmin(d, axis=1)

# ---------- simple k-means in Lab space ----------
def kmeans_lab(lab_data, k, iters=25, seed=42):
    rng = np.random.default_rng(seed)
    n = lab_data.shape[0]
    k = min(k, n)
    # k-means++ init
    centers = np.empty((k,3))
    first = rng.integers(0, n)
    centers[0] = lab_data[first]
    dist2 = np.full(n, np.inf)
    for i in range(1, k):
        d = np.linalg.norm(lab_data - centers[i-1], axis=1)**2
        dist2 = np.minimum(dist2, d)
        probs = dist2 / dist2.sum() if dist2.sum() > 0 else None
        idx = rng.choice(n, p=probs) if probs is not None else rng.integers(0,n)
        centers[i] = lab_data[idx]
    assign = np.zeros(n, dtype=int)
    for _ in range(iters):
        d = np.linalg.norm(lab_data[:,None,:] - centers[None,:,:], axis=-1)
        new_assign = np.argmin(d, axis=1)
        if np.array_equal(new_assign, assign):
            assign = new_assign
            break
        assign = new_assign
        for j in range(k):
            mask = assign == j
            if mask.sum() > 0:
                centers[j] = lab_data[mask].mean(axis=0)
    return centers, assign

# ---------- image pipeline ----------
def build_pattern(img_path, grid_w, grid_h=None, palette_size=40, upscale_cell=24):
    if grid_h is None:
        grid_h = grid_w
    im = Image.open(img_path)
    if im.mode in ("RGBA","LA") or (im.mode=="P" and "transparency" in im.info):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255,255,255))
        bg.paste(im, mask=im.split()[-1])
        im = bg
    else:
        im = im.convert("RGB")

    w,h = im.size
    # center-crop to target aspect ratio
    target_ratio = grid_w / grid_h
    cur_ratio = w / h
    if cur_ratio > target_ratio:
        new_w = int(h * target_ratio)
        left = (w - new_w)//2
        im = im.crop((left, 0, left+new_w, h))
    else:
        new_h = int(w / target_ratio)
        top = (h - new_h)//2
        im = im.crop((0, top, w, top+new_h))

    small = im.resize((grid_w, grid_h), Image.Resampling.BOX)
    arr = np.array(small).reshape(-1,3).astype(np.float64)  # (N,3)
    lab = rgb_to_lab(arr)

    centers, assign = kmeans_lab(lab, palette_size)
    center_pal_idx = nearest_palette(centers)  # for each cluster -> palette index

    pixel_pal_idx = center_pal_idx[assign]  # (N,)
    grid_codes = np.array(codes)[pixel_pal_idx].reshape(grid_h, grid_w)
    grid_hex = np.array([palette[i][1] for i in pixel_pal_idx]).reshape(grid_h, grid_w)

    return grid_codes, grid_hex, small

def luminance_hex(h):
    r,g,b = hex_to_rgb(h)/255.0
    return 0.299*r+0.587*g+0.114*b

def load_font(size, font_path=None):
    """Load a Unicode-capable font across macOS, Linux, and Windows."""
    candidates = [
        font_path,
        os.environ.get("PINDOU_FONT"),
        # macOS
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        # Linux
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        # Windows
        "C:/Windows/Fonts/msyhbd.ttc",
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        # Let Pillow/fontconfig resolve common family files when available.
        "DejaVuSans-Bold.ttf",
    ]
    seen = set()
    for candidate in candidates:
        if not candidate or candidate in seen:
            continue
        seen.add(candidate)
        try:
            return ImageFont.truetype(candidate, size)
        except (OSError, ValueError):
            continue
    return ImageFont.load_default()

def render_pattern(grid_codes, grid_hex, cell=24, out_path="pattern.png", font_path=None):
    gh, gw = grid_codes.shape
    W, H = gw*cell, gh*cell
    img = Image.new("RGB", (W,H), "white")
    draw = ImageDraw.Draw(img)
    fsize = max(8, int(cell*0.34))
    font = load_font(fsize, font_path)

    for r in range(gh):
        for c in range(gw):
            hexcol = grid_hex[r,c]
            code = grid_codes[r,c]
            x0, y0 = c*cell, r*cell
            x1, y1 = x0+cell, y0+cell
            draw.rectangle([x0,y0,x1,y1], fill="#"+hexcol)
            lum = luminance_hex(hexcol)
            txt_color = "black" if lum > 0.55 else "white"
            bbox = draw.textbbox((0,0), code, font=font)
            tw, th = bbox[2]-bbox[0], bbox[3]-bbox[1]
            draw.text((x0+(cell-tw)/2 - bbox[0], y0+(cell-th)/2 - bbox[1]), code, fill=txt_color, font=font)

    # grid lines
    for c in range(gw+1):
        w_line = 3 if c % 10 == 0 else 1
        color = (60,60,60) if c % 10 == 0 else (170,170,170)
        draw.line([(c*cell,0),(c*cell,H)], fill=color, width=w_line)
    for r in range(gh+1):
        w_line = 3 if r % 10 == 0 else 1
        color = (60,60,60) if r % 10 == 0 else (170,170,170)
        draw.line([(0,r*cell),(W,r*cell)], fill=color, width=w_line)

    img.save(out_path)
    return img

def build_legend(grid_codes, grid_hex, out_path="legend.png"):
    flat_codes = grid_codes.flatten()
    flat_hex = grid_hex.flatten()
    uniq, counts = np.unique(flat_codes, return_counts=True)
    order = np.argsort(-counts)
    uniq, counts = uniq[order], counts[order]
    code_to_hex = {}
    for cd, hx in zip(flat_codes, flat_hex):
        code_to_hex[cd] = hx

    row_h = 34
    W = 460
    H = row_h*(len(uniq)+1) + 20
    img = Image.new("RGB", (W,H), "white")
    draw = ImageDraw.Draw(img)
    font = load_font(16)
    font_small = load_font(14)

    draw.text((10,8), "色号", font=font, fill="black")
    draw.text((120,8), "颜色", font=font, fill="black")
    draw.text((230,8), "数量(颗)", font=font, fill="black")
    draw.line([(0,row_h),(W,row_h)], fill=(0,0,0), width=2)

    total = flat_codes.shape[0]
    for i,(cd,cnt) in enumerate(zip(uniq, counts)):
        y = row_h*(i+1)
        draw.text((10, y+8), cd, font=font_small, fill="black")
        hx = code_to_hex[cd]
        draw.rectangle([120, y+6, 200, y+26], fill="#"+hx, outline="black")
        draw.text((230, y+8), f"{cnt}  ({cnt/total*100:.1f}%)", font=font_small, fill="black")
    img.save(out_path)
    return img, dict(zip(uniq.tolist(), counts.tolist())), total

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("image")
    p.add_argument("--grid", type=int, default=58)
    p.add_argument("--colors", type=int, default=40)
    p.add_argument("--cell", type=int, default=24)
    p.add_argument("--out", default="output")
    args = p.parse_args()

    grid_codes, grid_hex, small = build_pattern(args.image, args.grid, palette_size=args.colors)
    render_pattern(grid_codes, grid_hex, cell=args.cell, out_path=args.out+"_pattern.png")
    small.resize((args.grid*args.cell, args.grid*args.cell), Image.NEAREST).save(args.out+"_preview_pixelated.png")
    legend_img, counts, total = build_legend(grid_codes, grid_hex, out_path=args.out+"_legend.png")
    print("grid:", grid_codes.shape, "colors used:", len(counts), "total beads:", total)
    print(sorted(counts.items(), key=lambda x:-x[1])[:10])
