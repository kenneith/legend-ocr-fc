
import json
import base64
from io import BytesIO
from typing import Dict, Any, List

from PIL import Image
import pytesseract
from pytesseract import Output


def _normalize_languages(params: Dict[str, Any]) -> str:
    lang_str = params.get("languages") or params.get("lang") or ""
    lang_str = lang_str.strip()
    if not lang_str:
        return "chi_tra+eng"
    lang_str = lang_str.replace(",", "+")
    return lang_str


def run_ocr_light(image_bytes: bytes, params: Dict[str, Any]) -> Dict[str, Any]:
    img = Image.open(BytesIO(image_bytes)).convert("RGB")
    w, h = img.size

    lang = _normalize_languages(params)

    data = pytesseract.image_to_data(img, lang=lang, output_type=Output.DICT)

    items: List[Dict[str, Any]] = []
    n = len(data["text"])
    for i in range(n):
        text = (data["text"][i] or "").strip()
        if not text:
            continue

        try:
            conf_val = float(data["conf"][i])
        except Exception:
            conf_val = -1.0

        x = int(data["left"][i])
        y = int(data["top"][i])
        w_box = int(data["width"][i])
        h_box = int(data["height"][i])

        items.append({
            "text": text,
            "left": x,
            "top": y,
            "right": x + w_box,
            "bottom": y + h_box,
            "confidence": conf_val / 100.0 if conf_val >= 0 else None,
        })

    return {
        "width": w,
        "height": h,
        "items": items,
    }


def aliyun_fc_handler(environ, start_response):
    try:
        content_length = int(environ.get("CONTENT_LENGTH") or 0)
    except ValueError:
        content_length = 0

    body_bytes = environ["wsgi.input"].read(content_length)
    try:
        req = json.loads(body_bytes.decode("utf-8"))
    except Exception:
        start_response("400 Bad Request", [("Content-Type", "application/json")])
        return [json.dumps({"error": "invalid json"}).encode("utf-8")]

    image_b64 = req.get("image_base64")
    if not image_b64:
        start_response("400 Bad Request", [("Content-Type", "application/json")])
        return [json.dumps({"error": "image_base64 missing"}).encode("utf-8")]

    params = req.get("params") or {}

    try:
        img_bytes = base64.b64decode(image_b64)
        ocr_result = run_ocr_light(img_bytes, params)
    except Exception as e:
        start_response("500 Internal Server Error", [("Content-Type", "application/json")])
        return [json.dumps({"error": str(e)}).encode("utf-8")]

    resp_body = json.dumps(ocr_result, ensure_ascii=False).encode("utf-8")
    headers = [
        ("Content-Type", "application/json; charset=utf-8"),
        ("Content-Length", str(len(resp_body))),
    ]
    start_response("200 OK", headers)
    return [resp_body]


# 給 Docker + gunicorn 用的 WSGI 入口
def wsgi_app(environ, start_response):
    return aliyun_fc_handler(environ, start_response)
