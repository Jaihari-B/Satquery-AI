from controller.registry import register
from tools import vlm

PROMPT = "Describe this satellite image in detail, mentioning land cover and visible structures."


@register("caption", "qwen2vl_caption", "Natural-language description of a single satellite image")
def run(question, images):
    if not vlm.available():
        return vlm.unavailable_result()
    answer, confidence = vlm.generate(images[0].path, PROMPT, max_new_tokens=160)
    return {
        "answer": answer,
        "evidence": {"model_loaded": True, "model": "Qwen2-VL-2B"},
        "overlay_image": None,
        "confidence": confidence,
    }
