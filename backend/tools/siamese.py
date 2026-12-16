import os
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import torchvision

import config

TILE = 256
BATCH = 8
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)
_STATE = {"model": None, "tried": False, "error": None}


def block(i, o):
    return nn.Sequential(
        nn.Conv2d(i, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(inplace=True),
        nn.Conv2d(o, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(inplace=True),
    )


def up(x):
    return F.interpolate(x, scale_factor=2, mode="bilinear", align_corners=False)


class SiameseUNet(nn.Module):
    def __init__(self):
        super().__init__()
        base = torchvision.models.resnet18(weights=None)
        self.stem = nn.Sequential(base.conv1, base.bn1, base.relu)
        self.pool = base.maxpool
        self.layers = nn.ModuleList([base.layer1, base.layer2, base.layer3, base.layer4])
        chans = [64, 64, 128, 256, 512]
        self.fuse = nn.ModuleList([block(2 * c, c) for c in chans])
        self.dec3 = block(512 + 256, 256)
        self.dec2 = block(256 + 128, 128)
        self.dec1 = block(128 + 64, 64)
        self.dec0 = block(64 + 64, 64)
        self.head = nn.Conv2d(64, 1, 1)

    def encode(self, x):
        feats = [self.stem(x)]
        x = self.pool(feats[0])
        for layer in self.layers:
            x = layer(x)
            feats.append(x)
        return feats

    def forward(self, a, b):
        fa, fb = self.encode(a), self.encode(b)
        d = [f(torch.cat([torch.abs(x - y), x + y], 1)) for f, x, y in zip(self.fuse, fa, fb)]
        x = self.dec3(torch.cat([up(d[4]), d[3]], 1))
        x = self.dec2(torch.cat([up(x), d[2]], 1))
        x = self.dec1(torch.cat([up(x), d[1]], 1))
        x = self.dec0(torch.cat([up(x), d[0]], 1))
        return self.head(up(x))


def load():
    if _STATE["tried"]:
        return _STATE["model"]
    _STATE["tried"] = True
    path = os.path.join(config.BASE_DIR, "models", "siamese_change.pt")
    if not os.path.isfile(path):
        _STATE["error"] = "weights file not found"
        return None
    try:
        model = SiameseUNet()
        model.load_state_dict(torch.load(path, map_location="cpu"))
        _STATE["model"] = model.eval()
    except Exception as exc:
        _STATE["error"] = str(exc)
    return _STATE["model"]


def available():
    return load() is not None


def _normalize(rgb):
    array = (rgb.astype(np.float32) / 255.0 - MEAN) / STD
    return torch.from_numpy(array.transpose(2, 0, 1))


def predict(rgb_before, rgb_after):
    model = load()
    height, width = rgb_before.shape[:2]
    pad = ((0, (-height) % TILE), (0, (-width) % TILE), (0, 0))
    a = _normalize(np.pad(rgb_before, pad, mode="edge"))
    b = _normalize(np.pad(rgb_after, pad, mode="edge"))
    padded_h, padded_w = a.shape[1:]
    probs = np.zeros((padded_h, padded_w), dtype=np.float32)
    coords = [(y, x) for y in range(0, padded_h, TILE) for x in range(0, padded_w, TILE)]
    with torch.no_grad():
        for start in range(0, len(coords), BATCH):
            chunk = coords[start:start + BATCH]
            ta = torch.stack([a[:, y:y + TILE, x:x + TILE] for y, x in chunk])
            tb = torch.stack([b[:, y:y + TILE, x:x + TILE] for y, x in chunk])
            out = torch.sigmoid(model(ta, tb))[:, 0].numpy()
            for (y, x), tile in zip(chunk, out):
                probs[y:y + TILE, x:x + TILE] = tile
    return probs[:height, :width]