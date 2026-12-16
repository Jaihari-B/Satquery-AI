import os
from typing import List, Optional

import tools  # noqa: F401
from controller.intent import classify
from controller.registry import get_tool
from controller.validator import InputError, load_image_info, validate
from audit.logger import Trace


class ValidationFailed(Exception):
    def __init__(self, errors):
        super().__init__("validation failed")
        self.errors = errors


def run_pipeline(
    question: str,
    paths: List[str],
    modalities: Optional[List[str]],
    trace_dir: str,
    overlay_dir: Optional[str] = None,
) -> dict:
    trace = Trace(question, trace_dir)
    declared = list(modalities or [])
    declared += [None] * (len(paths) - len(declared))
    response = {"trace_id": trace.trace_id}
    try:
        with trace.step("load_inputs", {"files": len(paths)}) as out:
            infos = [load_image_info(path, mod) for path, mod in zip(paths, declared)]
            out["images"] = [info.to_dict() for info in infos]

        with trace.step("classify_intent", {"question": question}) as out:
            task, intent_confidence = classify(question, [info.modality for info in infos])
            out["task"] = task
            out["confidence"] = intent_confidence

        with trace.step("validate_inputs", {"task": task}) as out:
            result = validate(task, infos)
            out.update(result.to_dict())
            if not result.ok:
                raise ValidationFailed(result.errors)

        tool = get_tool(task)
        with trace.step("run_tool", {"tool": tool.name, "task": task}) as out:
            output = tool.run(question, infos)
            overlay_image = output.pop("overlay_image", None)
            overlay_url = None
            if overlay_image is not None and overlay_dir:
                os.makedirs(overlay_dir, exist_ok=True)
                overlay_name = f"{trace.trace_id}.png"
                overlay_image.save(os.path.join(overlay_dir, overlay_name))
                overlay_url = f"/api/overlays/{overlay_name}"
            out["evidence"] = output["evidence"]
            out["tool_confidence"] = output["confidence"]
            out["overlay"] = overlay_url

        response.update(
            {
                "status": "ok",
                "task": task,
                "tool": tool.name,
                "answer": output["answer"],
                "evidence": output["evidence"],
                "overlay": overlay_url,
                "confidence": round(intent_confidence * output["confidence"], 2),
                "warnings": result.warnings + output.get("warnings", []),
            }
        )
    except ValidationFailed as exc:
        trace.status = "rejected"
        response.update({"status": "rejected", "errors": exc.errors})
    except InputError as exc:
        trace.status = "rejected"
        response.update({"status": "rejected", "errors": [exc.to_dict()]})
    except Exception as exc:
        trace.status = "error"
        response.update({"status": "error", "errors": [{"code": "internal_error", "message": str(exc)}]})
    finally:
        trace.save()
    response["trace"] = trace.to_dict()
    return response
