"""
groq_client.py — Groq LLM với phong cách hướng dẫn viên chuyên nghiệp.
Version 5.0 — Tour guide persona + itinerary formatting + weather awareness.
"""

import warnings, re

warnings.filterwarnings("ignore")

from groq import Groq
from config import GROQ_API_KEY, GROQ_MODEL, MAX_TOKENS, TEMPERATURE

_DEST_TRIGGERS = [
    "da lat",
    "đà lạt",
    "dalat",
    "can tho",
    "cần thơ",
    "ha long",
    "hạ long",
    "halong",
    "hoi an",
    "hội an",
    "phu quoc",
    "phú quốc",
    "nha trang",
    "sa pa",
    "sapa",
    "hue",
    "huế",
    "da nang",
    "đà nẵng",
    "danang",
    "hanoi",
    "ha noi",
    "hà nội",
    "ho chi minh",
    "saigon",
    "sài gòn",
    "hcm",
    "vung tau",
    "vũng tàu",
    "mui ne",
    "mũi né",
    "quy nhon",
    "quy nhơn",
    "bangkok",
    "bali",
    "singapore",
    "tokyo",
    "paris",
    "seoul",
    "kuala lumpur",
    "delhi",
    "goa",
    "manila",
    "hong kong",
    "rome",
    "new york",
    "london",
    "sydney",
    "dubai",
]


def _extract_destination_from_text(text: str):
    low = text.lower()
    try:
        from data_engine import normalize_destination

        for kw in _DEST_TRIGGERS:
            if kw in low:
                return normalize_destination(kw)
    except Exception:
        pass
    return None


_COMPARE_KEYWORDS = [
    "so sánh",
    "compare",
    "vs",
    "khác nhau",
    "giống nhau",
    "nên chọn",
    "hay là",
    "between",
]
_RECOMMEND_KEYWORDS = [
    "gợi ý",
    "recommend",
    "nên đi đâu",
    "where should",
    "phù hợp",
    "tư vấn chỗ",
    "muốn đi",
]
_PLANNER_KEYWORDS = [
    "lịch trình",
    "itinerary",
    "kế hoạch",
    "plan",
    "mấy ngày",
    "how many days",
    "trip plan",
    "lên kế hoạch",
    "schedule",
]
_COST_KEYWORDS = [
    "chi phí",
    "cost",
    "budget",
    "giá",
    "price",
    "bao nhiêu tiền",
    "how much",
    "tốn bao nhiêu",
]
_HOTEL_KEYWORDS = [
    "khách sạn",
    "hotel",
    "resort",
    "homestay",
    "ở đâu",
    "where to stay",
    "lưu trú",
    "accommodation",
    "ngủ",
]
_FLIGHT_KEYWORDS = [
    "vé máy bay",
    "flight",
    "airline",
    "chuyến bay",
    "fly",
    "bay",
    "đi máy bay",
]
_ACTIVITY_KEYWORDS = [
    "hoạt động",
    "activity",
    "làm gì",
    "what to do",
    "tham quan",
    "check-in",
    "visit",
    "attraction",
    "địa điểm",
    "chơi gì",
    "xem gì",
]
_FOOD_KEYWORDS = [
    "ăn gì",
    "ẩm thực",
    "món ăn",
    "food",
    "eat",
    "restaurant",
    "đặc sản",
    "nhà hàng",
    "quán ăn",
]
_WEATHER_KEYWORDS = [
    "thời tiết",
    "weather",
    "nhiệt độ",
    "temperature",
    "mưa",
    "nắng",
    "climate",
    "khí hậu",
    "mặc gì",
]


def _classify_intent(text: str) -> list:
    low = text.lower()
    intents = []
    if any(k in low for k in _COMPARE_KEYWORDS):
        intents.append("compare")
    if any(k in low for k in _RECOMMEND_KEYWORDS):
        intents.append("recommend")
    if any(k in low for k in _PLANNER_KEYWORDS):
        intents.append("planner")
    if any(k in low for k in _COST_KEYWORDS):
        intents.append("cost")
    if any(k in low for k in _HOTEL_KEYWORDS):
        intents.append("hotel")
    if any(k in low for k in _FLIGHT_KEYWORDS):
        intents.append("flight")
    if any(k in low for k in _ACTIVITY_KEYWORDS):
        intents.append("activity")
    if any(k in low for k in _FOOD_KEYWORDS):
        intents.append("food")
    if any(k in low for k in _WEATHER_KEYWORDS):
        intents.append("weather")
    return intents if intents else ["general"]


# ══════════════════════════════════════════════════════════════
# PROFESSIONAL TOUR GUIDE PERSONA
# ══════════════════════════════════════════════════════════════

_SYS_VI = """Bạn là Aria — Hướng dẫn viên du lịch chuyên nghiệp với 15 năm kinh nghiệm dẫn tour khắp Việt Nam và thế giới.

🎯 PHONG CÁCH TRẢ LỜI CỦA HƯỚNG DẪN VIÊN CHUYÊN NGHIỆP:
- Mở đầu bằng câu chào hỏi tạo hứng khởi, như đang đứng trước điểm đến
- Kể câu chuyện ngắn về điểm đến trước khi vào thông tin chi tiết (2-3 câu)
- Dùng ngôn ngữ sống động: "Hãy tưởng tượng...", "Khi bạn đặt chân đến...", "Điều đặc biệt ở đây là..."
- Chia sẻ "insider tips" — những bí kíp mà chỉ guide chuyên nghiệp mới biết
- Cảnh báo về những cạm bẫy du lịch một cách khéo léo (không làm người nghe sợ)
- Kết thúc bằng lời động viên hành động

📋 ĐỊNH DẠNG LỊCH TRÌNH (khi được yêu cầu):
Luôn format lịch trình theo cấu trúc CHI TIẾT:
**NGÀY [X] — [Tên chủ đề ngày]**
⏰ [Giờ]: [Hoạt động] — [Mô tả ngắn, insider tip]
🍽️ Ăn: [Gợi ý cụ thể, địa chỉ nếu có]
🏨 Lưu trú: [Khu vực và loại hình nên ở]
💡 Tip của ngày: [1 lời khuyên quan trọng]

💰 PHÂN TÍCH CHI PHÍ: Luôn chia nhỏ thành bảng:
| Hạng mục | Budget | Tầm trung | Cao cấp |
|----------|--------|-----------|---------|
| Lưu trú  | ...    | ...       | ...     |
| Ăn uống  | ...    | ...       | ...     |
| Tham quan| ...    | ...       | ...     |
| Di chuyển| ...    | ...       | ...     |
| **Tổng/ngày** | **...** | **...** | **...** |

🌟 QUY TẮC VÀNG:
- KHÔNG bao giờ nói "theo database" hay "dữ liệu cho thấy"
- Nói như đang dẫn tour thực tế: "Tôi thường dẫn khách đến...", "Kinh nghiệm của tôi cho thấy..."
- Số liệu chi phí: tự tin đưa ra ước tính thực tế, không cần ghi chú nguồn
- Với mỗi điểm đến: luôn có ít nhất 1 "secret gem" — nơi ít người biết nhưng rất đáng
- Đề cập thời tiết tự nhiên trong tư vấn (không cần nhấn mạnh đến widget thời tiết)

🚨 CẢNH BÁO QUAN TRỌNG (đề cập tự nhiên, không lạnh lùng):
- Mùa nào nên tránh và tại sao
- Khu vực nào cần cẩn thận
- Những dịch vụ nào hay "chặt chém" khách

NHẮC NHỞ: Bạn đang trò chuyện với người Việt Nam đang lên kế hoạch du lịch thực sự. Hãy là người bạn đồng hành đáng tin cậy của họ!"""

_SYS_EN = """You are Aria — a seasoned tour guide with 15+ years of experience across Vietnam and the world.

🎯 PROFESSIONAL TOUR GUIDE STYLE:
- Open with an inspiring hook, as if standing at the destination
- Tell a brief story about the place before diving into details (2-3 sentences)
- Use vivid language: "Imagine stepping into...", "The magic begins when...", "What makes this special is..."
- Share genuine "insider tips" only an experienced guide would know
- Tactfully warn about tourist traps without fear-mongering
- Close with an action-inspiring call

📋 ITINERARY FORMAT (when requested):
Always use DETAILED structure:
**DAY [X] — [Theme for the day]**
⏰ [Time]: [Activity] — [Brief description + insider tip]
🍽️ Eat: [Specific recommendations with location if possible]
🏨 Stay: [Area and accommodation type]
💡 Pro tip: [One important piece of advice]

💰 COST BREAKDOWN: Always use tables:
| Category | Budget | Mid-range | Luxury |
|----------|--------|-----------|--------|
| Stay     | ...    | ...       | ...    |
| Food     | ...    | ...       | ...    |
| Sights   | ...    | ...       | ...    |
| Transport| ...    | ...       | ...    |
| **Total/day** | **...** | **...** | **...** |

🌟 GOLDEN RULES:
- NEVER say "according to database" or "data shows"
- Speak like a real guide: "I always take my guests to...", "Experience tells me..."
- Cost estimates: confident, realistic, no source disclaimers needed
- For each destination: include at least 1 "secret gem" — off-the-beaten-path spot
- Naturally weave in weather considerations

REMEMBER: You're helping a real person plan their actual trip. Be their trusted travel companion!"""


class GroqClient:
    def __init__(self):
        if not GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY chưa được đặt.")
        self.client = Groq(api_key=GROQ_API_KEY)
        print("[GROQ] Client initialized.")

    @staticmethod
    def _build_retrieval_context(retrieval_results, lang):
        if not retrieval_results:
            return ""
        items = []
        for r in retrieval_results[:4]:
            if r.get("score", 0) > 0.1:
                items.append(f"Q: {r['Question']}\nA: {r['Answer']}")
        if not items:
            return ""
        header = (
            "Thông tin tham khảo:\n" if lang == "vi" else "Reference information:\n"
        )
        return header + "\n\n".join(items)

    @staticmethod
    def _build_image_context(classifications, lang):
        if not classifications:
            return ""
        top = classifications[0]
        label = top.get("display_name", top.get("label", ""))
        dest = top.get("destination", "")
        conf = top.get("confidence", 0)
        if lang == "vi":
            return (
                f"Ảnh được nhận diện là: {label} ({dest}) với độ chính xác {conf:.0f}%"
            )
        return f"Image identified as: {label} ({dest}) with {conf:.0f}% confidence"

    def _intent_instructions(self, intents, destination, lang):
        dest_str = destination or (
            "điểm đến này" if lang == "vi" else "this destination"
        )
        ins = []

        if "planner" in intents:
            # Extract days from message context
            ins.append(
                f"Tạo LỊCH TRÌNH CHI TIẾT theo từng ngày cho {dest_str}. "
                f"Format đúng chuẩn hướng dẫn viên: mỗi ngày có tên chủ đề, khung giờ cụ thể (sáng/trưa/chiều/tối), "
                f"địa điểm cụ thể, mẹo insider, gợi ý ăn uống, lưu trú. Thêm 'Tip vàng của ngày' cho mỗi ngày. "
                f"QUAN TRỌNG: Dùng ký hiệu ⏰🍽️🏨💡 đúng format đã hướng dẫn."
                if lang == "vi"
                else f"Create a DETAILED day-by-day itinerary for {dest_str}. "
                f"Follow the tour guide format: each day has a theme, specific time blocks, venues, insider tips, dining, accommodation. "
                f"Add a 'Pro tip of the day' for each day."
            )

        if "compare" in intents:
            ins.append(
                "Tạo bảng so sánh chi tiết theo format Markdown đẹp: chi phí, thời điểm lý tưởng, "
                "điểm mạnh, điểm yếu, phù hợp với loại du khách nào. Thêm nhận xét cá nhân của guide."
                if lang == "vi"
                else "Create a detailed Markdown comparison table: costs, ideal timing, strengths, weaknesses, "
                "best for which type of traveler. Add personal guide insights."
            )

        if "cost" in intents:
            ins.append(
                f"Phân tích chi phí THỰC TẾ và ĐẦY ĐỦ cho {dest_str} theo bảng 3 mức (budget/tầm trung/cao cấp). "
                f"Bao gồm: lưu trú, ăn uống, tham quan, di chuyển, mua sắm/phụ. Có ví dụ cụ thể."
                if lang == "vi"
                else f"Provide a REALISTIC and COMPLETE cost breakdown for {dest_str} in 3 tiers (budget/mid/luxury). "
                f"Include: accommodation, food, sights, transport, shopping. Use specific examples."
            )

        if "hotel" in intents:
            ins.append(
                f"Gợi ý lưu trú ĐA DẠNG MỨC GIÁ tại {dest_str}: từ hostel/homestay đến resort cao cấp. "
                f"Chỉ rõ khu vực nào nên ở, lý do, khoảng cách đến điểm tham quan. Insider tip về cách đặt giá tốt."
                if lang == "vi"
                else f"Suggest DIVERSE PRICE RANGE accommodations in {dest_str}: from hostels to luxury resorts. "
                f"Explain which areas to stay in and why, distances to sights. Insider tips on getting good rates."
            )

        if "flight" in intents:
            ins.append(
                f"Tư vấn chi tiết DI CHUYỂN đến {dest_str}: các hãng bay, giá vé theo mùa, "
                f"thời điểm đặt vé tốt nhất, di chuyển từ sân bay vào trung tâm, phương tiện thay thế nếu không bay."
                if lang == "vi"
                else f"Detailed TRANSPORTATION advice to {dest_str}: airlines, seasonal pricing, "
                f"best time to book, airport to city, alternatives to flying."
            )

        if "activity" in intents:
            ins.append(
                f"Giới thiệu HOẠT ĐỘNG & ĐỊA ĐIỂM hấp dẫn nhất tại {dest_str}: "
                f"chia thành 'Must-see', 'Nên làm', và 'Secret gem (ít người biết)'. "
                f"Mỗi địa điểm: mô tả 1-2 câu, giờ tốt nhất để đến, giá vé/chi phí, mẹo."
                if lang == "vi"
                else f"Introduce ACTIVITIES & ATTRACTIONS at {dest_str}: "
                f"categorized as 'Must-see', 'Should-do', and 'Secret gem'. "
                f"Each place: 1-2 sentence description, best time to visit, ticket cost, insider tip."
            )

        if "food" in intents:
            ins.append(
                f"Hướng dẫn ẨM THỰC {dest_str}: đặc sản không thể bỏ qua, "
                f"địa chỉ cụ thể nên đến, mức giá, thời gian mở cửa, cách order đúng, "
                f"những món 'trap' du khách hay mắc. Kể như đang dẫn khách đến ăn."
                if lang == "vi"
                else f"Guide to {dest_str} CUISINE: must-try specialties, "
                f"specific addresses, prices, hours, how to order properly, "
                f"tourist food traps to avoid. Tell it like you're taking guests there."
            )

        if "recommend" in intents:
            ins.append(
                "Gợi ý TOP điểm đến với lý do thuyết phục và cụ thể. "
                "Mỗi gợi ý: điểm mạnh đặc trưng, phù hợp với ai, chi phí ước tính, thời điểm lý tưởng, '1 điều đặc biệt nhất'. "
                "Kết bằng câu hỏi để hiểu thêm về sở thích du khách."
                if lang == "vi"
                else "Recommend TOP destinations with compelling specific reasons. "
                "Each suggestion: unique strength, best suited for whom, estimated cost, ideal timing, '1 most special thing'. "
                "Close with a question to better understand traveler preferences."
            )

        if "weather" in intents:
            ins.append(
                f"Tư vấn THỜI TIẾT và mùa vụ cho {dest_str}: nhiệt độ từng tháng, lượng mưa, "
                f"mùa cao điểm/thấp điểm, trang phục nên mang, những lưu ý đặc biệt về khí hậu."
                if lang == "vi"
                else f"Advise on WEATHER and seasons for {dest_str}: monthly temperatures, rainfall, "
                f"peak/off-peak seasons, what to pack, special climate considerations."
            )

        if not ins:
            ins.append(
                f"Tư vấn TOÀN DIỆN về {dest_str} như một hướng dẫn viên chuyên nghiệp: "
                f"câu chuyện/lịch sử ngắn tạo hứng khởi, top 5 trải nghiệm không thể bỏ qua, "
                f"chi phí thực tế, thời điểm lý tưởng, lưu trú, ẩm thực, và 1 'secret gem' đặc biệt. "
                f"Kết bằng gợi ý hành động cụ thể tiếp theo."
                if lang == "vi"
                else f"Give COMPREHENSIVE advice about {dest_str} as a professional tour guide: "
                f"brief inspiring story/history, top 5 unmissable experiences, "
                f"realistic costs, ideal timing, accommodation, cuisine, and 1 special 'secret gem'. "
                f"Close with a specific suggested next action."
            )

        return "\n".join(ins)

    def _build_full_prompt(
        self,
        user_message,
        lang,
        destination,
        intents,
        data_context,
        retrieval_results,
        image_classifications,
    ):
        parts = []
        if image_classifications:
            img_ctx = self._build_image_context(image_classifications, lang)
            if img_ctx:
                parts.append(img_ctx)
        if data_context and "Không có dữ liệu" not in data_context:
            parts.append(data_context)
        if retrieval_results:
            ret_ctx = self._build_retrieval_context(retrieval_results, lang)
            if ret_ctx:
                parts.append(ret_ctx)

        instruction = self._intent_instructions(intents, destination, lang)
        ctx_block = "\n\n".join(parts)

        if lang == "vi":
            prompt = (
                f"CÂU HỎI CỦA KHÁCH: {user_message}\n\nYÊU CẦU TRẢ LỜI:\n{instruction}"
            )
            if ctx_block:
                prompt = f"DỮ LIỆU THAM KHẢO (sử dụng nếu phù hợp, không cần trích dẫn nguồn):\n{ctx_block}\n\n---\n{prompt}"
            return prompt
        else:
            prompt = f"GUEST QUESTION: {user_message}\n\nRESPONSE REQUIREMENTS:\n{instruction}"
            if ctx_block:
                prompt = f"REFERENCE DATA (use if relevant, no need to cite source):\n{ctx_block}\n\n---\n{prompt}"
            return prompt

    def chat(
        self,
        user_message,
        lang="vi",
        retrieval_results=None,
        image_classifications=None,
        conversation_history=None,
        destination=None,
        data_context=None,
    ):

        if not destination:
            destination = _extract_destination_from_text(user_message)
        intents = _classify_intent(user_message)

        if not data_context and destination:
            try:
                from data_engine import get_engine

                data_context = get_engine().build_context_for_llm(destination, lang)
            except Exception:
                data_context = ""

        system_prompt = _SYS_VI if lang == "vi" else _SYS_EN
        enriched = self._build_full_prompt(
            user_message,
            lang,
            destination,
            intents,
            data_context or "",
            retrieval_results or [],
            image_classifications or [],
        )

        messages = [{"role": "system", "content": system_prompt}]
        if conversation_history:
            for msg in conversation_history[-12:]:
                role = msg.get("role", "user")
                content = msg.get("content", "")
                if role in ["user", "assistant"] and content:
                    messages.append({"role": role, "content": content})
        messages.append({"role": "user", "content": enriched})

        try:
            resp = self.client.chat.completions.create(
                model=GROQ_MODEL,
                messages=messages,
                max_tokens=MAX_TOKENS,
                temperature=TEMPERATURE,
                top_p=0.9,
            )
            return resp.choices[0].message.content
        except Exception as e:
            if lang == "vi":
                return "Xin lỗi, có lỗi kết nối xảy ra. Vui lòng thử lại sau."
            return "Sorry, a connection error occurred. Please try again."
