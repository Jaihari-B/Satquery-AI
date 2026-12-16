import numpy as np

from controller.rasters import blur, clean_mask, otsu, tint, to_rgb
from controller.registry import register
from tools import siamese

MIN_DIFFERENCE = 8.0
THRESHOLD = 0.5
BENCHMARK_F1 = 0.8859


def _evidence(mask, after):
    total = int(mask.size)
    changed = int(mask.sum())
    evidence = {
        "assumed_order": "first image is the earlier date",
        "changed_pixels": changed,
        "total_pixels": total,
        "changed_percent": round(100.0 * changed / total, 2),
        "unit": "pixels",
    }
    if after.pixel_area_m2:
        evidence["changed_area_m2"] = round(changed * after.pixel_area_m2, 1)
        evidence["unit"] = "m2"
    return evidence


def _answer(evidence, noun):
    changed = evidence["changed_pixels"]
    if changed == 0:
        return f"No significant {noun} was detected between the two images."
    text = f"About {evidence['changed_percent']}% of the scene shows {noun} ({changed:,} of {evidence['total_pixels']:,} pixels)."
    if "changed_area_m2" in evidence:
        text += f" That is roughly {evidence['changed_area_m2']:,.0f} m2."
    return text


def _run_model(images):
    before, after = images[0], images[1]
    rgb_before, rgb_after = to_rgb(before), to_rgb(after)
    probs = siamese.predict(rgb_before, rgb_after)
    mask = probs > THRESHOLD
    evidence = _evidence(mask, after)
    evidence.update(
        {
            "method": "siamese_resnet18_unet",
            "scope": "building change",
            "benchmark_f1_levir_cd_test": BENCHMARK_F1,
        }
    )
    changed = evidence["changed_pixels"]
    confidence = float(probs[mask].mean()) if changed else float(1.0 - probs.max())
    return {
        "answer": _answer(evidence, "building change"),
        "evidence": evidence,
        "overlay_image": tint(rgb_after, [(mask, (255, 40, 40))]),
        "confidence": round(confidence, 2),
        "warnings": [
            {
                "code": "trained_on_building_change",
                "message": "Model was trained on 0.5 m Google Earth imagery for building change; results on other imagery are not yet validated",
            }
        ],
    }


def _run_baseline(images):
    before, after = images[0], images[1]
    rgb_before, rgb_after = to_rgb(before), to_rgb(after)
    difference = np.abs(blur(rgb_before) - blur(rgb_after)).mean(axis=2)
    if difference.max() < MIN_DIFFERENCE:
        mask = np.zeros(difference.shape, dtype=bool)
        threshold, separability = 0.0, 0.0
    else:
        threshold, separability = otsu(difference)
        mask = clean_mask(difference > threshold)
    evidence = _evidence(mask, after)
    evidence.update({"method": "image_differencing_otsu", "threshold": round(threshold, 2)})
    changed = evidence["changed_pixels"]
    confidence = 0.7 if changed == 0 else round(min(0.9, max(0.3, separability)), 2)
    return {
        "answer": _answer(evidence, "change"),
        "evidence": evidence,
        "overlay_image": tint(rgb_after, [(mask, (255, 40, 40))]),
        "confidence": confidence,
        "warnings": [
            {"code": "baseline_method", "message": "Trained weights not found; using the classical baseline detector"}
        ],
    }


@register("change", "siamese_change", "Bi-temporal change detection with change-map statistics")
def run(question, images):
    if siamese.available():
        return _run_model(images)
    return _run_baseline(images)