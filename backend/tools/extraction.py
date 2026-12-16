import numpy as np

from controller.rasters import blur, clean_mask, otsu, tint, to_gray, to_rgb
from controller.registry import register

CONFIDENCE_CAP = 0.6


def _excess_green(rgb):
    channels = rgb.astype(np.float32)
    return 2 * channels[..., 1] - channels[..., 0] - channels[..., 2]


@register("extraction", "optical_sar_unet", "Built-up and water extraction from an optical-SAR pair")
def run(question, images):
    optical = next(info for info in images if info.modality == "optical")
    sar = next(info for info in images if info.modality == "sar")
    rgb = to_rgb(optical)
    backscatter = to_gray(sar)
    scaled = np.log1p(np.clip(backscatter, 0, None))
    scaled = (255 * (scaled - scaled.min()) / max(scaled.max() - scaled.min(), 1e-9)).astype(np.uint8)
    smooth = blur(scaled)
    threshold, separability = otsu(smooth)
    vegetation = _excess_green(rgb) > 20
    water = clean_mask((smooth <= threshold) & ~vegetation)
    built_up = clean_mask((smooth > threshold) & ~vegetation & ~water)
    total = int(water.size)
    water_percent = round(100.0 * water.sum() / total, 2)
    built_percent = round(100.0 * built_up.sum() / total, 2)
    evidence = {
        "method": "sar_backscatter_otsu_with_optical_greenness",
        "built_up_percent": built_percent,
        "water_percent": water_percent,
        "built_up_pixels": int(built_up.sum()),
        "water_pixels": int(water.sum()),
        "total_pixels": total,
    }
    pixel_area = optical.pixel_area_m2
    if pixel_area:
        evidence["built_up_area_m2"] = round(float(built_up.sum()) * pixel_area, 1)
        evidence["water_area_m2"] = round(float(water.sum()) * pixel_area, 1)
    answer = f"Built-up area covers about {built_percent}% of the scene and water about {water_percent}%."
    return {
        "answer": answer,
        "evidence": evidence,
        "overlay_image": tint(rgb, [(water, (40, 120, 255)), (built_up, (255, 140, 30))]),
        "confidence": round(min(CONFIDENCE_CAP, max(0.2, separability)), 2),
        "warnings": [
            {
                "code": "baseline_method",
                "message": "Extraction uses a heuristic baseline until the trained U-Net is installed",
            }
        ],
    }
