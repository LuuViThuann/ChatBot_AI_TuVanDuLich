"""
image_classifier.py — Phân loại địa điểm du lịch từ ảnh.

=== STREAMLIT CLOUD COMPATIBLE VERSION ===

Thay đổi kiến trúc:
  TRƯỚC: CLIP local (~600MB model, cần torch nặng, hay lỗi khi deploy)
  SAU:   Groq Vision API (meta-llama/llama-4-scout-17b-16e-instruct) — gọi API, không cần download model

Ưu điểm:
  ✅ Không cần CLIP, open-clip-torch, git install
  ✅ Deploy Streamlit Cloud không lỗi
  ✅ Tính năng nhận diện địa điểm vẫn hoạt động bình thường
  ✅ main.py không cần sửa — interface classify() giữ nguyên
"""

import os
import base64
import warnings
import io
import json
import re

warnings.filterwarnings("ignore")

from PIL import Image
from config import GROQ_API_KEY

# ══════════════════════════════════════════════════════════════════
# GROQ VISION MODELS — thử lần lượt theo thứ tự ưu tiên
# ══════════════════════════════════════════════════════════════════

GROQ_VISION_MODELS = [
    "meta-llama/llama-4-scout-17b-16e-instruct",  # Llama 4 Scout — vision, ưu tiên nhất
    "meta-llama/llama-4-maverick-17b-128e-instruct",  # Llama 4 Maverick — vision
    "llava-v1.5-7b-4096-preview",  # LLaVA — fallback
]

# ══════════════════════════════════════════════════════════════════
# DESTINATION DATA — dùng để map kết quả Groq về label chuẩn
# ══════════════════════════════════════════════════════════════════

LABEL_TO_CATEGORY = {
    "Ha Long Bay": "Natural Wonder",
    "Hoi An Ancient Town": "Historical Site",
    "Da Lat": "Mountain City",
    "Can Tho Floating Market": "Cultural Experience",
    "Phu Quoc": "Island Beach",
    "Sa Pa": "Mountain",
    "Hue Imperial City": "Historical Site",
    "Da Nang": "Beach City",
    "Nha Trang": "Beach",
    "Hanoi Old Quarter": "City",
    "Ho Chi Minh City": "City",
    "Angkor Wat": "Historical Site",
    "Bali": "Island",
    "Bangkok": "City",
    "Tokyo": "City",
    "Paris": "City",
    "Beach": "Beach",
    "Mountain": "Mountain",
    "Temple": "Temple",
    "City": "City",
    "Waterfall": "Waterfall",
    "Cave": "Cave",
    "Rice Terrace": "Natural Wonder",
    "Market": "Market",
}

DESTINATION_MAPPING = {
    "Ha Long Bay": "Ha Long",
    "Hoi An Ancient Town": "Hoi An",
    "Da Lat": "Da Lat",
    "Can Tho Floating Market": "Can Tho",
    "Phu Quoc": "Phu Quoc",
    "Sa Pa": "Sa Pa",
    "Hue Imperial City": "Hue",
    "Da Nang": "Da Nang",
    "Nha Trang": "Nha Trang",
    "Hanoi Old Quarter": "Hanoi",
    "Ho Chi Minh City": "Ho Chi Minh City",
    "Angkor Wat": "Siem Reap",
    "Bali": "Bali",
    "Bangkok": "Bangkok",
    "Tokyo": "Tokyo",
    "Paris": "Paris",
    "Beach": "Unknown Beach",
    "Mountain": "Unknown Mountain",
    "Temple": "Unknown Temple",
    "City": "Unknown City",
    "Waterfall": "Unknown Waterfall",
    "Cave": "Unknown Cave",
    "Rice Terrace": "Unknown Rice Terrace",
    "Market": "Unknown Market",
}

# ══════════════════════════════════════════════════════════════════
# VISION PROMPT
# ══════════════════════════════════════════════════════════════════

VISION_PROMPT = """You are an expert travel destination identifier. Analyze this travel photo.

Identify the location shown. Match it to one of these known destinations if possible:

Vietnam: Ha Long Bay, Hoi An Ancient Town, Da Lat, Can Tho Floating Market, Phu Quoc,
Sa Pa, Hue Imperial City, Da Nang, Nha Trang, Hanoi Old Quarter, Ho Chi Minh City

Southeast Asia: Angkor Wat, Bali, Bangkok

International: Tokyo, Paris

Generic categories (use if no specific match): Beach, Mountain, Temple, City, Waterfall, Cave, Rice Terrace, Market

Respond ONLY with valid JSON (no markdown, no extra text):
{
  "label": "exact label from the list above",
  "destination": "city or region name",
  "category": "type of place (Beach/Mountain/City/Historical Site/etc)",
  "confidence": number 0-100,
  "description": "brief description of what you see",
  "is_specific": true or false
}

If the image is NOT a travel/landmark photo:
{"label": "NOT_TRAVEL", "destination": "Unknown", "category": "Unknown", "confidence": 0, "description": "Not a travel photo", "is_specific": false}
"""

# ══════════════════════════════════════════════════════════════════
# HELPERS
# ══════════════════════════════════════════════════════════════════


def _pil_to_base64(img: Image.Image, max_size: int = 448) -> str:
    """Resize và encode ảnh thành base64 JPEG để gửi API."""
    img = img.convert("RGB")
    img.thumbnail((max_size, max_size), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode("utf-8")


# ══════════════════════════════════════════════════════════════════
# IMAGE CLASSIFIER — dùng Groq Vision API
# ══════════════════════════════════════════════════════════════════


class ImageClassifier:
    """
    Travel destination classifier dùng Groq Vision API.
    Interface giữ nguyên so với phiên bản CLIP cũ → main.py không cần sửa.
    """

    def __init__(self):
        self.labels = list(LABEL_TO_CATEGORY.keys())
        self._client = None
        self._active_model = None
        self._init_groq()
        print("[IMG] ✅ ImageClassifier (Groq Vision) ready.")

    # ──────────────────────────────────────
    def _init_groq(self):
        if not GROQ_API_KEY:
            print("[IMG] ⚠️ GROQ_API_KEY chưa đặt — image classification disabled.")
            return
        try:
            from groq import Groq

            self._client = Groq(api_key=GROQ_API_KEY)
            self._active_model = GROQ_VISION_MODELS[0]
            print(f"[IMG] ✅ Groq Vision client ready (model: {self._active_model})")
        except Exception as e:
            print(f"[IMG] ❌ Groq init failed: {e}")
            self._client = None

    # ──────────────────────────────────────
    def set_labels_from_df(self, df):
        """Tương thích interface cũ — không làm gì vì dùng curated labels."""
        pass

    # ──────────────────────────────────────
    def _call_groq_vision(self, img_b64: str) -> dict | None:
        """
        Gọi Groq Vision API, thử lần lượt các model vision.
        Trả về dict kết quả hoặc None nếu thất bại.
        """
        for model in GROQ_VISION_MODELS:
            try:
                print(f"[IMG] Thử model: {model}")
                response = self._client.chat.completions.create(
                    model=model,
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:image/jpeg;base64,{img_b64}"
                                    },
                                },
                                {"type": "text", "text": VISION_PROMPT},
                            ],
                        }
                    ],
                    max_tokens=300,
                    temperature=0.1,
                )

                raw = response.choices[0].message.content.strip()
                print(f"[IMG] Raw response ({model}): {raw[:200]}")

                # Bỏ markdown fences nếu có
                raw = re.sub(r"```(?:json)?\s*", "", raw).strip()
                raw = raw.rstrip("`").strip()

                # Tìm JSON object
                match = re.search(r"\{.*?\}", raw, re.DOTALL)
                if match:
                    result = json.loads(match.group())
                    self._active_model = model
                    print(f"[IMG] ✅ Nhận diện thành công với {model}: {result}")
                    return result

                print(f"[IMG] ⚠️ Không tìm được JSON trong response: {raw[:150]}")

            except Exception as e:
                err_str = str(e)
                print(f"[IMG] ⚠️ Model {model} lỗi: {err_str}")
                # Nếu lỗi không phải do model không support vision → dừng ngay
                vision_errors = (
                    "does not support",
                    "not supported",
                    "invalid model",
                    "model_not_found",
                )
                if not any(kw in err_str.lower() for kw in vision_errors):
                    print("[IMG] Lỗi không phải do model vision → dừng thử.")
                    break
                continue

        print("[IMG] ❌ Tất cả model vision đều thất bại.")
        return None

    # ──────────────────────────────────────
    def _normalize_label(self, label: str) -> str:
        """
        Map label từ Groq về label chuẩn trong LABEL_TO_CATEGORY.
        Fuzzy match theo tên, không phân biệt hoa/thường.
        """
        label_clean = label.strip()

        # Exact match trước
        if label_clean in LABEL_TO_CATEGORY:
            return label_clean

        # Case-insensitive match
        label_low = label_clean.lower()
        for known in LABEL_TO_CATEGORY:
            if known.lower() == label_low:
                return known

        # Partial match (e.g. "Halong Bay" → "Ha Long Bay")
        for known in LABEL_TO_CATEGORY:
            if label_low in known.lower() or known.lower() in label_low:
                return known

        # Keyword match
        keywords_map = {
            "halong": "Ha Long Bay",
            "hoi an": "Hoi An Ancient Town",
            "dalat": "Da Lat",
            "can tho": "Can Tho Floating Market",
            "phu quoc": "Phu Quoc",
            "sapa": "Sa Pa",
            "hue": "Hue Imperial City",
            "danang": "Da Nang",
            "nha trang": "Nha Trang",
            "hanoi": "Hanoi Old Quarter",
            "saigon": "Ho Chi Minh City",
            "hcmc": "Ho Chi Minh City",
            "angkor": "Angkor Wat",
        }
        for kw, mapped in keywords_map.items():
            if kw in label_low:
                return mapped

        # Fallback về generic category nếu có trong label
        for generic in [
            "Beach",
            "Mountain",
            "Temple",
            "City",
            "Waterfall",
            "Cave",
            "Rice Terrace",
            "Market",
        ]:
            if generic.lower() in label_low:
                return generic

        return "City"  # default cuối cùng

    # ──────────────────────────────────────
    def classify(self, image_path_or_pil, top_k: int = 3) -> list[dict]:
        """
        Nhận diện địa điểm du lịch từ ảnh.
        Returns list[dict]: label, destination, category, confidence, display_name, is_specific
        """
        # Load ảnh
        if isinstance(image_path_or_pil, str):
            img = Image.open(image_path_or_pil).convert("RGB")
        else:
            img = image_path_or_pil.convert("RGB")

        # Groq Vision không available
        if self._client is None:
            return self._unavailable_result(
                "GROQ_API_KEY chưa đặt hoặc Groq init thất bại."
            )

        # Encode ảnh → base64
        img_b64 = _pil_to_base64(img, max_size=448)

        # Gọi Groq Vision
        result = self._call_groq_vision(img_b64)

        if result is None:
            return self._unavailable_result(
                "Không thể phân tích ảnh — model vision chưa sẵn sàng. Kiểm tra log."
            )

        # NOT_TRAVEL từ Groq
        if result.get("label") == "NOT_TRAVEL":
            return [
                {
                    "label": "NOT_TRAVEL",
                    "destination": "Unknown",
                    "category": "Unknown",
                    "confidence": 0.0,
                    "display_name": "Không phải ảnh du lịch",
                    "is_specific": False,
                    "description": result.get("description", ""),
                    "error": "Ảnh không phải địa điểm du lịch. Vui lòng gửi ảnh phong cảnh, di tích, bãi biển...",
                }
            ]

        # Parse kết quả chính
        raw_label = str(result.get("label", "City")).strip()
        label = self._normalize_label(raw_label)
        destination = str(
            result.get("destination", DESTINATION_MAPPING.get(label, label))
        ).strip()
        category = str(
            result.get("category", LABEL_TO_CATEGORY.get(label, "General"))
        ).strip()
        confidence = float(result.get("confidence", 70))
        description = str(result.get("description", ""))
        is_specific = bool(
            result.get(
                "is_specific",
                label
                not in [
                    "Beach",
                    "Mountain",
                    "Temple",
                    "City",
                    "Waterfall",
                    "Cave",
                    "Rice Terrace",
                    "Market",
                ],
            )
        )

        # Ưu tiên destination từ DESTINATION_MAPPING nếu có
        if label in DESTINATION_MAPPING:
            destination = DESTINATION_MAPPING[label]

        top_result = {
            "label": label,
            "destination": destination,
            "category": category,
            "confidence": confidence,
            "display_name": label,
            "is_specific": is_specific,
            "description": description,
        }

        results = [top_result]

        # Thêm generic fallback nếu confidence thấp và top_k > 1
        if confidence < 75 and top_k > 1:
            fallback_label = category if category in LABEL_TO_CATEGORY else "City"
            if fallback_label != label:
                results.append(
                    {
                        "label": fallback_label,
                        "destination": DESTINATION_MAPPING.get(
                            fallback_label, fallback_label
                        ),
                        "category": LABEL_TO_CATEGORY.get(fallback_label, "General"),
                        "confidence": max(5.0, 100 - confidence - 15),
                        "display_name": fallback_label,
                        "is_specific": False,
                        "description": "",
                    }
                )

        return results[:top_k]

    # ──────────────────────────────────────
    def _unavailable_result(self, reason: str) -> list[dict]:
        return [
            {
                "label": "Unknown",
                "destination": "Unknown",
                "category": "General",
                "confidence": 0.0,
                "display_name": "Không thể nhận diện",
                "is_specific": False,
                "description": reason,
            }
        ]

    # ──────────────────────────────────────
    def get_destinations(self) -> list[str]:
        return [
            DESTINATION_MAPPING.get(l, l)
            for l in self.labels
            if "Unknown" not in DESTINATION_MAPPING.get(l, l)
        ]
