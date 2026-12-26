"""Pasa a JPEG las imágenes de rugosidad que Blender exporta en PNG, sin tocar nada más del GLB. Uso: roughness.py a.glb [b.glb…]

De ellas solo cuenta el canal verde: se guarda en gris. No toca las que llevan color, transparencia o metal."""
import io
import json
import struct
import sys

from PIL import Image


def convert(path: str) -> None:
    data = open(path, "rb").read()
    size = struct.unpack_from("<I", data, 12)[0]
    doc, body = json.loads(data[20 : 20 + size]), data[28 + size :]
    pngs = {i for i, image in enumerate(doc.get("images", [])) if image.get("mimeType") == "image/png"}
    for material in doc["materials"]:
        pbr = material.get("pbrMetallicRoughness", {})
        others = [pbr.get("baseColorTexture"), material.get("normalTexture"), material.get("emissiveTexture")]
        if pbr.get("metallicFactor", 1) != 0:
            others.append(pbr.get("metallicRoughnessTexture"))
        pngs -= {doc["textures"][slot["index"]]["source"] for slot in others if slot}
    if not pngs:
        return
    fresh = {}
    for i in pngs:
        view = doc["images"][i]["bufferView"]
        start = doc["bufferViews"][view].get("byteOffset", 0)
        green = Image.open(io.BytesIO(body[start : start + doc["bufferViews"][view]["byteLength"]])).convert("RGB").getchannel("G")
        out = io.BytesIO()
        green.save(out, "JPEG", quality=92, optimize=True)
        fresh[view] = out.getvalue()
        doc["images"][i]["mimeType"] = "image/jpeg"
    # se recolocan solo los trozos del búfer que viaja en el archivo
    slices = [(v, view) for v, owner in enumerate(doc["bufferViews"]) for view in [owner.get("extensions", {}).get("EXT_meshopt_compression", owner)] if view.get("buffer", 0) == 0]
    packed = bytearray()
    for v, view in slices:
        start = view.get("byteOffset", 0)
        chunk = fresh.get(v, body[start : start + view["byteLength"]])
        packed += b"\0" * (-len(packed) % 16)
        view["byteOffset"], view["byteLength"] = len(packed), len(chunk)
        packed += chunk
    doc["buffers"][0]["byteLength"] = len(packed)
    packed += b"\0" * (-len(packed) % 4)
    text = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    head = struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(packed)) + struct.pack("<I4s", len(text), b"JSON")
    open(path, "wb").write(head + text + struct.pack("<I4s", len(packed), b"BIN\0") + packed)
    print(f"{path}: {len(pngs)} imágenes, {len(data) / 1e6:.1f} → {(28 + len(text) + len(packed)) / 1e6:.1f} MB")


for name in sys.argv[1:]:
    convert(name)
