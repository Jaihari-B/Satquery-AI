import math
import os
from dataclasses import dataclass, field, asdict
from typing import List, Optional

from PIL import Image

try:
    import rasterio
except ImportError:
    rasterio = None

ALLOWED_EXTENSIONS = {".tif", ".tiff", ".png", ".jpg", ".jpeg"}
TIFF_EXTENSIONS = {".tif", ".tiff"}
MODALITIES = {"optical", "sar"}
SAR_HINTS = ("sar", "s1_", "sentinel1", "sentinel-1", "_vv", "_vh", "risat")
TASK_COUNTS = {"vqa": (1, 1), "caption": (1, 1), "change": (2, 2), "extraction": (2, 2)}


class InputError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message

    def to_dict(self):
        return {"code": self.code, "message": self.message}


@dataclass
class ImageInfo:
    path: str
    name: str
    width: int
    height: int
    bands: int
    georeferenced: bool
    crs: Optional[str]
    modality: str
    format: str
    pixel_area_m2: Optional[float] = None

    def to_dict(self):
        data = asdict(self)
        data.pop("path")
        return data


@dataclass
class ValidationResult:
    errors: List[dict] = field(default_factory=list)
    warnings: List[dict] = field(default_factory=list)

    @property
    def ok(self):
        return not self.errors

    def to_dict(self):
        return {"ok": self.ok, "errors": self.errors, "warnings": self.warnings}


def _issue(code, message):
    return {"code": code, "message": message}


def _pixel_area(src):
    if not src.crs:
        return None
    width = abs(src.transform.a)
    height = abs(src.transform.e)
    if src.crs.is_geographic:
        latitude = (src.bounds.top + src.bounds.bottom) / 2
        return round(width * 111320 * math.cos(math.radians(latitude)) * height * 110540, 4)
    return round(width * height, 4)


def _read_geometry(path, ext):
    try:
        if ext in TIFF_EXTENSIONS and rasterio is not None:
            with rasterio.open(path) as src:
                crs = src.crs.to_string() if src.crs else None
                return src.width, src.height, src.count, crs, _pixel_area(src)
        with Image.open(path) as img:
            width, height = img.size
            return width, height, len(img.getbands()), None, None
    except Exception as exc:
        raise InputError("unreadable_image", f"{os.path.basename(path)} could not be read: {exc}")


def _resolve_modality(name, declared):
    if declared:
        value = declared.strip().lower()
        if value not in MODALITIES:
            raise InputError("invalid_modality", f"{name}: modality must be one of {sorted(MODALITIES)}")
        return value
    lowered = name.lower()
    if any(hint in lowered for hint in SAR_HINTS):
        return "sar"
    return "optical"


def load_image_info(path, declared_modality=None):
    name = os.path.basename(path)
    ext = os.path.splitext(name)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise InputError("unsupported_format", f"{name}: unsupported format '{ext or 'none'}'")
    if not os.path.isfile(path):
        raise InputError("missing_file", f"{name}: file not found")
    width, height, bands, crs, pixel_area = _read_geometry(path, ext)
    return ImageInfo(
        path=path,
        name=name,
        width=width,
        height=height,
        bands=bands,
        georeferenced=crs is not None,
        crs=crs,
        modality=_resolve_modality(name, declared_modality),
        format=ext.lstrip("."),
        pixel_area_m2=pixel_area,
    )


def validate(task, infos):
    result = ValidationResult()
    if task not in TASK_COUNTS:
        result.errors.append(_issue("unknown_task", f"unknown task '{task}'"))
        return result
    minimum, maximum = TASK_COUNTS[task]
    if not minimum <= len(infos) <= maximum:
        expected = str(minimum) if minimum == maximum else f"{minimum}-{maximum}"
        result.errors.append(
            _issue("image_count", f"'{task}' needs {expected} image(s), received {len(infos)}")
        )
        return result
    if len(infos) == 2:
        first, second = infos
        if (first.width, first.height) != (second.width, second.height):
            result.errors.append(
                _issue(
                    "size_mismatch",
                    f"image sizes differ: {first.width}x{first.height} vs {second.width}x{second.height}",
                )
            )
        if task == "change" and first.modality != second.modality:
            result.errors.append(
                _issue("modality_mismatch", "change detection needs both images from the same sensor type")
            )
        if task == "extraction" and {first.modality, second.modality} != {"optical", "sar"}:
            result.errors.append(
                _issue("modality_pair", "extraction needs one optical image and one SAR image")
            )
        if first.georeferenced and second.georeferenced and first.crs != second.crs:
            result.errors.append(
                _issue("crs_mismatch", f"coordinate systems differ: {first.crs} vs {second.crs}")
            )
    if task in ("change", "extraction") and not all(info.georeferenced for info in infos):
        result.warnings.append(
            _issue("missing_georeference", "georeferencing missing; areas will be reported in pixels")
        )
    return result
