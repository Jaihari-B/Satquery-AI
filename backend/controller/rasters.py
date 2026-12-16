import numpy as np
from PIL import Image, ImageFilter

try:
    import rasterio
except ImportError:
    rasterio = None


def read_array(info):
    if info.format in ("tif", "tiff") and rasterio is not None:
        with rasterio.open(info.path) as src:
            return src.read().astype(np.float32)
    with Image.open(info.path) as img:
        if img.mode in ("L", "I", "I;16", "F"):
            return np.asarray(img, dtype=np.float32)[None]
        return np.asarray(img.convert("RGB"), dtype=np.float32).transpose(2, 0, 1)


def to_rgb(info):
    data = read_array(info)
    if data.shape[0] >= 3:
        data = data[:3]
    else:
        data = np.repeat(data[:1], 3, axis=0)
    if data.max() > 255:
        data = np.clip(data / 3000.0 * 255.0, 0, 255)
    return np.clip(data, 0, 255).astype(np.uint8).transpose(1, 2, 0)


def to_gray(info):
    return read_array(info)[0]


def otsu(values, bins=256):
    flat = values.ravel()
    low, high = float(flat.min()), float(flat.max())
    if high - low < 1e-9:
        return low, 0.0
    hist, edges = np.histogram(flat, bins=bins, range=(low, high))
    hist = hist.astype(np.float64)
    centers = (edges[:-1] + edges[1:]) / 2
    weight_bg = np.cumsum(hist)
    weight_fg = hist.sum() - weight_bg
    sum_total = (hist * centers).sum()
    sum_bg = np.cumsum(hist * centers)
    with np.errstate(divide="ignore", invalid="ignore"):
        mean_bg = sum_bg / weight_bg
        mean_fg = (sum_total - sum_bg) / weight_fg
        between = weight_bg * weight_fg * (mean_bg - mean_fg) ** 2
    between = np.nan_to_num(between)
    index = int(np.argmax(between))
    total_var = ((centers - sum_total / hist.sum()) ** 2 * hist).sum()
    separability = float(between[index] / total_var / hist.sum()) if total_var > 0 else 0.0
    return float(centers[index]), max(0.0, min(1.0, separability))


def clean_mask(mask, size=3):
    image = Image.fromarray((mask * 255).astype(np.uint8))
    image = image.filter(ImageFilter.MinFilter(size)).filter(ImageFilter.MaxFilter(size))
    return np.asarray(image) > 127


def blur(array, radius=1.5):
    return np.asarray(Image.fromarray(array).filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32)


def tint(rgb, masks_and_colors, alpha=0.55):
    out = rgb.astype(np.float32).copy()
    for mask, color in masks_and_colors:
        color = np.array(color, dtype=np.float32)
        out[mask] = out[mask] * (1 - alpha) + color * alpha
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
