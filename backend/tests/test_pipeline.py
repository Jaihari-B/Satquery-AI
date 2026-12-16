import json
import os

import numpy as np
import pytest
from PIL import Image

from app import create_app
from controller.intent import classify
from controller.pipeline import run_pipeline
from controller.validator import InputError, load_image_info, validate


def make_png(directory, name, size=(64, 64)):
    path = os.path.join(directory, name)
    Image.fromarray(np.random.randint(0, 255, (size[1], size[0], 3), dtype=np.uint8)).save(path)
    return path


@pytest.fixture
def dirs(tmp_path):
    traces = tmp_path / "traces"
    uploads = tmp_path / "uploads"
    traces.mkdir()
    uploads.mkdir()
    return tmp_path, str(traces), str(uploads)


def test_classify_change_question():
    task, confidence = classify("How much has built-up area increased between the two dates?", ["optical", "optical"])
    assert task == "change"
    assert 0 < confidence <= 1


def test_classify_caption_question():
    assert classify("Describe this image", ["optical"])[0] == "caption"


def test_classify_extraction_with_sar_pair():
    assert classify("Extract the water bodies", ["optical", "sar"])[0] == "extraction"


def test_classify_default_vqa():
    assert classify("hmm", ["optical"]) == ("vqa", 0.5)


def test_unsupported_format(dirs):
    tmp, _, _ = dirs
    path = tmp / "notes.txt"
    path.write_text("x")
    with pytest.raises(InputError) as exc:
        load_image_info(str(path))
    assert exc.value.code == "unsupported_format"


def test_sar_modality_inferred_from_name(dirs):
    tmp, _, _ = dirs
    info = load_image_info(make_png(str(tmp), "scene_s1_vv.png"))
    assert info.modality == "sar"


def test_declared_modality_overrides(dirs):
    tmp, _, _ = dirs
    info = load_image_info(make_png(str(tmp), "scene_s1_vv.png"), "optical")
    assert info.modality == "optical"


def test_change_needs_two_images(dirs):
    tmp, _, _ = dirs
    info = load_image_info(make_png(str(tmp), "a.png"))
    result = validate("change", [info])
    assert not result.ok
    assert result.errors[0]["code"] == "image_count"


def test_size_mismatch_rejected(dirs):
    tmp, _, _ = dirs
    a = load_image_info(make_png(str(tmp), "a.png", (64, 64)))
    b = load_image_info(make_png(str(tmp), "b.png", (32, 32)))
    result = validate("change", [a, b])
    assert any(item["code"] == "size_mismatch" for item in result.errors)


def test_modality_mismatch_rejected_for_change(dirs):
    tmp, _, _ = dirs
    a = load_image_info(make_png(str(tmp), "a.png"), "optical")
    b = load_image_info(make_png(str(tmp), "b.png"), "sar")
    result = validate("change", [a, b])
    assert any(item["code"] == "modality_mismatch" for item in result.errors)


def test_extraction_needs_optical_sar_pair(dirs):
    tmp, _, _ = dirs
    a = load_image_info(make_png(str(tmp), "a.png"), "optical")
    b = load_image_info(make_png(str(tmp), "b.png"), "optical")
    result = validate("extraction", [a, b])
    assert any(item["code"] == "modality_pair" for item in result.errors)


def test_pipeline_vqa_success_and_trace_saved(dirs):
    tmp, traces, _ = dirs
    path = make_png(str(tmp), "scene.png")
    response = run_pipeline("How many buildings are there?", [path], None, traces)
    assert response["status"] == "ok"
    assert response["task"] == "vqa"
    assert os.path.isfile(os.path.join(traces, f"{response['trace_id']}.json"))
    names = [step["name"] for step in response["trace"]["steps"]]
    assert names == ["load_inputs", "classify_intent", "validate_inputs", "run_tool"]


def test_pipeline_change_with_warning(dirs):
    tmp, traces, _ = dirs
    a = make_png(str(tmp), "before.png")
    b = make_png(str(tmp), "after.png")
    response = run_pipeline("What changed between before and after?", [a, b], None, traces)
    assert response["status"] == "ok"
    assert response["task"] == "change"
    assert response["warnings"][0]["code"] == "missing_georeference"


def test_pipeline_rejects_bad_input_and_logs(dirs):
    tmp, traces, _ = dirs
    a = make_png(str(tmp), "before.png")
    response = run_pipeline("What changed between the two dates?", [a], None, traces)
    assert response["status"] == "rejected"
    assert response["errors"][0]["code"] == "image_count"
    saved = json.load(open(os.path.join(traces, f"{response['trace_id']}.json")))
    assert saved["status"] == "rejected"


def test_api_flow(dirs):
    tmp, traces, uploads = dirs
    client = create_app(uploads, traces, str(tmp / "overlays")).test_client()
    assert client.get("/api/health").json["status"] == "ok"
    assert len(client.get("/api/tools").json["tools"]) == 4
    path = make_png(str(tmp), "scene.png")
    with open(path, "rb") as handle:
        response = client.post(
            "/api/query",
            data={"question": "Describe this image", "images": (handle, "scene.png")},
            content_type="multipart/form-data",
        )
    assert response.status_code == 200
    assert response.json["task"] == "caption"
    trace_id = response.json["trace_id"]
    assert client.get(f"/api/trace/{trace_id}").status_code == 200
    assert client.get("/api/trace/..%2Fetc").status_code == 404
    assert os.listdir(uploads) == []


def test_api_validation_errors(dirs):
    tmp, traces, uploads = dirs
    client = create_app(uploads, traces, str(tmp / "overlays")).test_client()
    assert client.post("/api/query", data={"question": ""}).status_code == 400
    assert client.post("/api/query", data={"question": "hi"}).status_code == 400


def make_geotiff(directory, name, epsg, size=32):
    import rasterio
    from rasterio.transform import from_origin

    path = os.path.join(directory, name)
    data = np.random.randint(0, 255, (1, size, size), dtype=np.uint8)
    with rasterio.open(
        path, "w", driver="GTiff", height=size, width=size, count=1, dtype="uint8",
        crs=f"EPSG:{epsg}", transform=from_origin(77.0, 11.0, 0.0001, 0.0001),
    ) as dst:
        dst.write(data)
    return path


def test_geotiff_is_georeferenced_and_no_warning(dirs):
    tmp, traces, _ = dirs
    a = make_geotiff(str(tmp), "before.tif", 4326)
    b = make_geotiff(str(tmp), "after.tif", 4326)
    response = run_pipeline("How much has the area changed?", [a, b], None, traces)
    assert response["status"] == "ok"
    assert all(item["code"] != "missing_georeference" for item in response["warnings"])


def test_crs_mismatch_rejected(dirs):
    tmp, traces, _ = dirs   
    a = make_geotiff(str(tmp), "before.tif", 4326)
    b = make_geotiff(str(tmp), "after.tif", 32643)
    response = run_pipeline("How much has the area changed?", [a, b], None, traces)
    assert response["status"] == "rejected"
    assert response["errors"][0]["code"] == "crs_mismatch"


def test_baseline_detector_measures_synthetic_change(dirs):
    from tools.change import _run_baseline

    tmp, traces, _ = dirs
    base = np.full((128, 128, 3), (80, 120, 60), dtype=np.uint8)
    changed = base.copy()
    changed[20:60, 30:70] = (180, 170, 165)
    a = os.path.join(str(tmp), "before.png")
    b = os.path.join(str(tmp), "after.png")
    Image.fromarray(base).save(a)
    Image.fromarray(changed).save(b)
    infos = [load_image_info(a), load_image_info(b)]
    result = _run_baseline(infos)
    expected = 100.0 * 40 * 40 / (128 * 128)
    assert abs(result["evidence"]["changed_percent"] - expected) < 1.5


def test_trained_model_returns_expected_fields(dirs):
    from tools import siamese

    if not siamese.available():
        pytest.skip("trained weights not installed")
    tmp, traces, _ = dirs
    a = make_png(str(tmp), "before.png", (256, 256))
    b = make_png(str(tmp), "after.png", (256, 256))
    response = run_pipeline("What changed between the two dates?", [a, b], None, traces, str(tmp / "overlays"))
    assert response["status"] == "ok"
    assert response["evidence"]["method"] == "siamese_resnet18_unet"
    assert 0.0 <= response["confidence"] <= 1.0


def test_change_tool_identical_images_report_no_change(dirs):
    tmp, traces, _ = dirs
    path = make_png(str(tmp), "same.png")
    response = run_pipeline("What changed between the two dates?", [path, path], None, traces)
    assert response["evidence"]["changed_pixels"] == 0


def test_extraction_returns_evidence(dirs):
    tmp, traces, _ = dirs
    optical = make_png(str(tmp), "optical.png")
    sar = make_png(str(tmp), "scene_s1_vv.png")
    response = run_pipeline("Extract the built-up area and water bodies", [optical, sar], None, traces, str(tmp / "overlays"))
    assert response["status"] == "ok"
    assert response["task"] == "extraction"
    assert "built_up_percent" in response["evidence"]
    assert any(item["code"] == "baseline_method" for item in response["warnings"])


def test_vqa_reports_model_unavailable(dirs):
    tmp, traces, _ = dirs
    path = make_png(str(tmp), "scene.png")
    response = run_pipeline("How many buildings are there?", [path], None, traces)
    assert response["confidence"] == 0.0
    assert any(item["code"] == "model_unavailable" for item in response["warnings"])
