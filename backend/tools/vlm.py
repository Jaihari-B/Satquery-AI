import math
import os

import config

_STATE = {"loaded": False, "model": None, "processor": None, "error": None}


def _load():
    if _STATE["loaded"]:
        return
    _STATE["loaded"] = True
    if not config.VLM_PATH:
        _STATE["error"] = "SATQUERY_VLM_PATH is not set"
        return
    try:
        from transformers import AutoProcessor, Qwen2VLForConditionalGeneration

        model = Qwen2VLForConditionalGeneration.from_pretrained(
            config.VLM_PATH, torch_dtype="auto", device_map="auto"
        )
        if config.VLM_ADAPTER and os.path.isdir(config.VLM_ADAPTER):
            from peft import PeftModel

            model = PeftModel.from_pretrained(model, config.VLM_ADAPTER)
        _STATE["model"] = model.eval()
        _STATE["processor"] = AutoProcessor.from_pretrained(config.VLM_PATH)
    except Exception as exc:
        _STATE["error"] = str(exc)


def available():
    _load()
    return _STATE["model"] is not None


def unavailable_reason():
    _load()
    return _STATE["error"] or "model not loaded"


def generate(image_path, prompt, max_new_tokens=128):
    _load()
    from PIL import Image

    model, processor = _STATE["model"], _STATE["processor"]
    image = Image.open(image_path).convert("RGB")
    messages = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}]
    text = processor.apply_chat_template(messages, add_generation_prompt=True)
    inputs = processor(text=[text], images=[image], return_tensors="pt").to(model.device)
    output = model.generate(
        **inputs, max_new_tokens=max_new_tokens, do_sample=False,
        output_scores=True, return_dict_in_generate=True,
    )
    scores = model.compute_transition_scores(output.sequences, output.scores, normalize_logits=True)
    mean_logprob = float(scores[0].float().mean())
    generated = output.sequences[:, inputs.input_ids.shape[1]:]
    answer = processor.batch_decode(generated, skip_special_tokens=True)[0].strip()
    return answer, round(math.exp(mean_logprob), 2)


def unavailable_result(reason=None):
    return {
        "answer": "The vision-language model is not loaded on this server, so this question cannot be answered yet.",
        "evidence": {"model_loaded": False},
        "overlay_image": None,
        "confidence": 0.0,
        "warnings": [
            {"code": "model_unavailable", "message": f"Vision-language model unavailable: {reason or unavailable_reason()}"}
        ],
    }
