from controller.registry import register
from tools import vlm


@register("vqa", "qwen2vl_vqa", "Visual question answering on a single satellite image")
def run(question, images):
    if not vlm.available():
        return vlm.unavailable_result()
    answer, confidence = vlm.generate(images[0].path, question)
    return {
        "answer": answer,
        "evidence": {"model_loaded": True, "model": "Qwen2-VL-2B"},
        "overlay_image": None,
        "confidence": confidence,
    }
