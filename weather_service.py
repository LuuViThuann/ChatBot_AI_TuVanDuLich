"""
weather_service.py — OpenWeatherMap API integration.
Returns clean HTML string, built via string concatenation (no nested f-strings).
"""

import os, random
import requests
from datetime import datetime
import warnings

warnings.filterwarnings("ignore")

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")
BASE_URL = "https://api.openweathermap.org/data/2.5"

CITY_MAP = {
    "Da Lat": {"q": "Da Lat,VN", "name_vi": "Đà Lạt"},
    "Can Tho": {"q": "Can Tho,VN", "name_vi": "Cần Thơ"},
    "Ha Long": {"q": "Ha Long,VN", "name_vi": "Hạ Long"},
    "Hoi An": {"q": "Hoi An,VN", "name_vi": "Hội An"},
    "Phu Quoc": {"q": "Phu Quoc,VN", "name_vi": "Phú Quốc"},
    "Nha Trang": {"q": "Nha Trang,VN", "name_vi": "Nha Trang"},
    "Sa Pa": {"q": "Sa Pa,VN", "name_vi": "Sa Pa"},
    "Hanoi": {"q": "Hanoi,VN", "name_vi": "Hà Nội"},
    "Ho Chi Minh City": {"q": "Ho Chi Minh City,VN", "name_vi": "TP. Hồ Chí Minh"},
    "Da Nang": {"q": "Da Nang,VN", "name_vi": "Đà Nẵng"},
    "Hue": {"q": "Hue,VN", "name_vi": "Huế"},
    "Vung Tau": {"q": "Vung Tau,VN", "name_vi": "Vũng Tàu"},
    "Mui Ne": {"q": "Phan Thiet,VN", "name_vi": "Mũi Né"},
    "Quy Nhon": {"q": "Quy Nhon,VN", "name_vi": "Quy Nhơn"},
    "Bangkok": {"q": "Bangkok,TH", "name_vi": "Bangkok"},
    "Bali": {"q": "Denpasar,ID", "name_vi": "Bali"},
    "Tokyo": {"q": "Tokyo,JP", "name_vi": "Tokyo"},
    "Paris": {"q": "Paris,FR", "name_vi": "Paris"},
    "Seoul": {"q": "Seoul,KR", "name_vi": "Seoul"},
    "Singapore": {"q": "Singapore,SG", "name_vi": "Singapore"},
    "Kuala Lumpur": {"q": "Kuala Lumpur,MY", "name_vi": "Kuala Lumpur"},
    "Rome": {"q": "Rome,IT", "name_vi": "Rome"},
    "New York": {"q": "New York,US", "name_vi": "New York"},
    "London": {"q": "London,GB", "name_vi": "London"},
    "Sydney": {"q": "Sydney,AU", "name_vi": "Sydney"},
    "Dubai": {"q": "Dubai,AE", "name_vi": "Dubai"},
}

WEATHER_EMOJI = {
    "01d": "☀️",
    "01n": "🌙",
    "02d": "⛅",
    "02n": "🌥️",
    "03d": "☁️",
    "03n": "☁️",
    "04d": "☁️",
    "04n": "☁️",
    "09d": "🌧️",
    "09n": "🌧️",
    "10d": "🌦️",
    "10n": "🌧️",
    "11d": "⛈️",
    "11n": "⛈️",
    "13d": "❄️",
    "13n": "❄️",
    "50d": "🌫️",
    "50n": "🌫️",
}

TRAVEL_ADVICE_VI = {
    "Clear": "Thời tiết đẹp, lý tưởng để tham quan ngoài trời và check-in!",
    "Clouds": "Trời nhiều mây, mát mẻ dễ chịu, thích hợp đi bộ tham quan.",
    "Rain": "Có mưa — nên mang theo áo mưa hoặc ô dù. Ưu tiên tham quan trong nhà.",
    "Drizzle": "Mưa phùn nhẹ, mang theo ô là đủ. Vẫn tham quan bình thường được.",
    "Thunderstorm": "Có giông bão, hạn chế ra ngoài. Dành thời gian thư giãn tại khách sạn.",
    "Snow": "Tuyết rơi! Cảnh đẹp nhưng cần mặc ấm kỹ. Cẩn thận đường trơn trượt.",
    "Mist": "Sương mù nhẹ, cảnh rất thơ mộng! Cẩn thận khi di chuyển.",
    "Fog": "Sương mù dày — lái xe cẩn thận. Không khí huyền bí rất đặc biệt!",
    "Haze": "Trời hơi mờ nhưng vẫn du lịch bình thường được.",
}

_MOCK_DB = {
    "Da Lat": {"temp": 20, "main": "Clouds", "desc": "Mây rải rác, mát mẻ", "hum": 75},
    "Can Tho": {
        "temp": 32,
        "main": "Clear",
        "desc": "Trời quang đãng, nắng",
        "hum": 70,
    },
    "Ha Long": {"temp": 27, "main": "Clear", "desc": "Ít mây, trời đẹp", "hum": 78},
    "Hoi An": {"temp": 30, "main": "Clouds", "desc": "Nhiều mây nhẹ", "hum": 80},
    "Phu Quoc": {"temp": 31, "main": "Clear", "desc": "Nắng đẹp, gió biển", "hum": 72},
    "Nha Trang": {
        "temp": 30,
        "main": "Clear",
        "desc": "Bầu trời quang đãng",
        "hum": 68,
    },
    "Sa Pa": {"temp": 15, "main": "Mist", "desc": "Sương mù nhẹ buổi sáng", "hum": 88},
    "Hanoi": {"temp": 28, "main": "Clouds", "desc": "Mây vừa phải", "hum": 76},
    "Ho Chi Minh City": {
        "temp": 34,
        "main": "Clear",
        "desc": "Nắng gắt, nóng",
        "hum": 65,
    },
    "Da Nang": {"temp": 29, "main": "Clear", "desc": "Nắng đẹp, gió nhẹ", "hum": 70},
    "Hue": {"temp": 28, "main": "Clouds", "desc": "Nhiều mây, dễ chịu", "hum": 78},
    "Bangkok": {"temp": 33, "main": "Clear", "desc": "Nắng, rất nóng", "hum": 68},
    "Bali": {"temp": 28, "main": "Clouds", "desc": "Mây nhẹ, ấm áp", "hum": 80},
    "Tokyo": {"temp": 18, "main": "Clear", "desc": "Mát mẻ, trời xanh", "hum": 55},
    "Paris": {"temp": 12, "main": "Clouds", "desc": "Nhiều mây, se lạnh", "hum": 72},
    "Seoul": {"temp": 15, "main": "Clear", "desc": "Trời đẹp, mát", "hum": 50},
    "Singapore": {"temp": 30, "main": "Rain", "desc": "Có mưa rào chiều", "hum": 85},
    "Dubai": {"temp": 38, "main": "Clear", "desc": "Nắng, rất nóng khô", "hum": 40},
}


def _mock_weather(destination):
    base = _MOCK_DB.get(
        destination, {"temp": 28, "main": "Clear", "desc": "Thời tiết ổn", "hum": 70}
    )
    temp = base["temp"] + random.randint(-2, 2)
    icon_map = {"Clear": "01d", "Rain": "10d", "Mist": "50d", "Fog": "50d"}
    icon = icon_map.get(base["main"], "03d")
    return {
        "destination_vi": CITY_MAP.get(destination, {}).get("name_vi", destination),
        "temp": temp,
        "feels_like": temp + random.randint(-3, 2),
        "temp_min": temp - 3,
        "temp_max": temp + 4,
        "humidity": base["hum"],
        "description": base["desc"],
        "main": base["main"],
        "emoji": WEATHER_EMOJI.get(icon, "🌤️"),
        "wind_speed": round(random.uniform(5, 20), 1),
        "visibility": 10,
        "advice": TRAVEL_ADVICE_VI.get(
            base["main"], "Thời tiết ổn, có thể du lịch bình thường."
        ),
        "source": "Demo",
        "is_mock": True,
    }


def _mock_forecast(destination):
    base_temp = _MOCK_DB.get(destination, {}).get("temp", 28)
    weekdays = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]
    icons = ["01d", "03d", "10d", "01d", "02d"]
    dt = datetime.now()
    return [
        {
            "weekday": weekdays[(dt.weekday() + i + 1) % 7],
            "day": "{:02d}/{:02d}".format((dt.day + i) % 28 + 1, dt.month),
            "emoji": WEATHER_EMOJI.get(icons[i], "🌤️"),
            "temp_max": base_temp + random.randint(0, 4),
            "temp_min": base_temp - random.randint(3, 7),
        }
        for i in range(5)
    ]


def get_weather(destination):
    if (
        not OPENWEATHER_API_KEY
        or OPENWEATHER_API_KEY == "your_openweathermap_api_key_here"
    ):
        return _mock_weather(destination)
    q = CITY_MAP.get(destination, {}).get("q", destination)
    try:
        r = requests.get(
            BASE_URL + "/weather",
            params={
                "q": q,
                "appid": OPENWEATHER_API_KEY,
                "units": "metric",
                "lang": "vi",
            },
            timeout=5,
        )
        if r.status_code != 200:
            return _mock_weather(destination)
        d = r.json()
        main = d.get("main", {})
        wobj = d.get("weather", [{}])[0]
        wind = d.get("wind", {})
        icon = wobj.get("icon", "01d")
        wm = wobj.get("main", "Clear")
        return {
            "destination_vi": CITY_MAP.get(destination, {}).get("name_vi", destination),
            "temp": round(main.get("temp", 0)),
            "feels_like": round(main.get("feels_like", 0)),
            "temp_min": round(main.get("temp_min", 0)),
            "temp_max": round(main.get("temp_max", 0)),
            "humidity": main.get("humidity", 0),
            "description": wobj.get("description", "").capitalize(),
            "main": wm,
            "emoji": WEATHER_EMOJI.get(icon, "🌤️"),
            "wind_speed": round(wind.get("speed", 0) * 3.6, 1),
            "visibility": d.get("visibility", 10000) // 1000,
            "advice": TRAVEL_ADVICE_VI.get(
                wm, "Thời tiết ổn, có thể du lịch bình thường."
            ),
            "source": "OpenWeatherMap",
            "is_mock": False,
        }
    except Exception:
        return _mock_weather(destination)


def get_forecast(destination):
    if (
        not OPENWEATHER_API_KEY
        or OPENWEATHER_API_KEY == "your_openweathermap_api_key_here"
    ):
        return _mock_forecast(destination)
    q = CITY_MAP.get(destination, {}).get("q", destination)
    try:
        r = requests.get(
            BASE_URL + "/forecast",
            params={
                "q": q,
                "appid": OPENWEATHER_API_KEY,
                "units": "metric",
                "lang": "vi",
                "cnt": 40,
            },
            timeout=5,
        )
        if r.status_code != 200:
            return _mock_forecast(destination)
        results, seen = [], set()
        for item in r.json().get("list", []):
            dt = datetime.fromtimestamp(item["dt"])
            ds = dt.strftime("%Y-%m-%d")
            if ds in seen:
                continue
            seen.add(ds)
            wobj = item.get("weather", [{}])[0]
            m = item.get("main", {})
            icon = wobj.get("icon", "01d")
            results.append(
                {
                    "weekday": ["T2", "T3", "T4", "T5", "T6", "T7", "CN"][dt.weekday()],
                    "day": dt.strftime("%d/%m"),
                    "emoji": WEATHER_EMOJI.get(icon, "🌤️"),
                    "temp_max": round(m.get("temp_max", m.get("temp", 0))),
                    "temp_min": round(m.get("temp_min", m.get("temp", 0))),
                }
            )
            if len(results) >= 5:
                break
        return results
    except Exception:
        return _mock_forecast(destination)


def build_weather_html(destination, lang="vi"):
    """
    Build weather card HTML using plain string concatenation.
    NO nested f-strings → no escaping issues when injected via st.markdown.
    """
    w = get_weather(destination)
    fc = get_forecast(destination)
    if not w:
        return ""

    # ── Forecast columns ────────────────────────────────────
    fc_parts = []
    for f in fc[:5]:
        fc_parts.append(
            '<div style="text-align:center;flex:1;min-width:46px;">'
            + '<div style="font-size:0.63rem;color:rgba(255,255,255,0.45);margin-bottom:1px;">'
            + str(f["weekday"])
            + "</div>"
            + '<div style="font-size:0.6rem;color:rgba(255,255,255,0.3);margin-bottom:5px;">'
            + str(f["day"])
            + "</div>"
            + '<div style="font-size:1.25rem;line-height:1;margin-bottom:5px;">'
            + str(f["emoji"])
            + "</div>"
            + '<div style="font-size:0.76rem;font-weight:700;color:white;">'
            + str(f["temp_max"])
            + "&deg;</div>"
            + '<div style="font-size:0.63rem;color:rgba(255,255,255,0.38);">'
            + str(f["temp_min"])
            + "&deg;</div>"
            + "</div>"
        )
    fc_html = "".join(fc_parts)

    # ── Demo badge ──────────────────────────────────────────
    badge = ""
    if w.get("is_mock"):
        badge = (
            '<span style="font-size:0.56rem;background:rgba(255,200,0,0.15);color:#e0b840;'
            'padding:1px 7px;border-radius:8px;margin-left:6px;vertical-align:middle;">Demo</span>'
        )

    # ── Assemble card ───────────────────────────────────────
    html = (
        '<div style="background:linear-gradient(160deg,#0f2a3a 0%,#091e2d 50%,#0d2535 100%);'
        "border-radius:16px;padding:18px 20px;margin:14px 0 4px;color:white;"
        'border:1px solid rgba(255,255,255,0.07);box-shadow:0 8px 28px rgba(0,0,0,0.3);">'
        # Label row
        + '<div style="font-size:0.58rem;letter-spacing:2.5px;text-transform:uppercase;'
        'color:rgba(255,255,255,0.32);margin-bottom:14px;display:flex;align-items:center;gap:6px;">'
        '<span style="width:6px;height:6px;border-radius:50%;background:#4db8ff;'
        'box-shadow:0 0 6px #4db8ff;display:inline-block;"></span>THỜI TIẾT HIỆN TẠI</div>'
        # City + emoji
        + '<div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:14px;">'
        + "<div>"
        + '<div style="font-size:1.1rem;font-weight:700;color:white;margin-bottom:3px;">'
        + str(w["destination_vi"])
        + badge
        + "</div>"
        + '<div style="font-size:0.78rem;color:rgba(255,255,255,0.58);">'
        + str(w["description"])
        + "</div>"
        + "</div>"
        + '<div style="font-size:2.6rem;line-height:1;margin-top:-4px;">'
        + str(w["emoji"])
        + "</div>"
        + "</div>"
        # Temperature
        + '<div style="display:flex;align-items:flex-end;gap:12px;margin-bottom:16px;">'
        + '<div style="font-size:3rem;font-weight:200;line-height:1;color:white;letter-spacing:-2px;">'
        + str(w["temp"])
        + "&deg;C</div>"
        + '<div style="padding-bottom:6px;">'
        + '<div style="font-size:0.7rem;color:rgba(255,255,255,0.48);">Cảm giác như '
        + str(w["feels_like"])
        + "&deg;C</div>"
        + '<div style="font-size:0.68rem;color:rgba(255,255,255,0.32);">'
        + str(w["temp_min"])
        + "&deg; &mdash; "
        + str(w["temp_max"])
        + "&deg;</div>"
        + "</div></div>"
        # Stats grid
        + '<div style="display:grid;grid-template-columns:1fr 1fr 1fr;'
        'background:rgba(255,255,255,0.05);border-radius:12px;overflow:hidden;margin-bottom:16px;">'
        + '<div style="padding:11px 0;text-align:center;">'
        + '<div style="font-size:1.05rem;margin-bottom:3px;">💧</div>'
        + '<div style="font-size:0.8rem;font-weight:600;color:white;">'
        + str(w["humidity"])
        + "%</div>"
        + '<div style="font-size:0.6rem;color:rgba(255,255,255,0.38);margin-top:1px;">Độ ẩm</div>'
        + "</div>"
        + '<div style="padding:11px 0;text-align:center;'
        'border-left:1px solid rgba(255,255,255,0.07);border-right:1px solid rgba(255,255,255,0.07);">'
        + '<div style="font-size:1.05rem;margin-bottom:3px;">💨</div>'
        + '<div style="font-size:0.8rem;font-weight:600;color:white;">'
        + str(w["wind_speed"])
        + " km/h</div>"
        + '<div style="font-size:0.6rem;color:rgba(255,255,255,0.38);margin-top:1px;">Gió</div>'
        + "</div>"
        + '<div style="padding:11px 0;text-align:center;">'
        + '<div style="font-size:1.05rem;margin-bottom:3px;">👁</div>'
        + '<div style="font-size:0.8rem;font-weight:600;color:white;">'
        + str(w["visibility"])
        + " km</div>"
        + '<div style="font-size:0.6rem;color:rgba(255,255,255,0.38);margin-top:1px;">Tầm nhìn</div>'
        + "</div>"
        + "</div>"  # end grid
        # 5-day forecast
        + '<div style="margin-bottom:14px;">'
        + '<div style="font-size:0.58rem;letter-spacing:2px;text-transform:uppercase;'
        'color:rgba(255,255,255,0.28);margin-bottom:10px;">DỰ BÁO 5 NGÀY</div>'
        + '<div style="display:flex;justify-content:space-between;gap:4px;">'
        + fc_html
        + "</div>"
        + "</div>"
        # Advice
        + '<div style="background:rgba(255,200,80,0.07);border:1px solid rgba(255,200,80,0.14);'
        'border-radius:10px;padding:10px 14px;">'
        + '<div style="font-size:0.73rem;color:rgba(255,218,130,0.88);line-height:1.6;">'
        + "&#128161; <strong>Lời khuyên:</strong> "
        + str(w["advice"])
        + "</div>"
        + "</div>"
        # Source
        + '<div style="text-align:right;margin-top:8px;">'
        + '<a href="https://openweathermap.org" target="_blank" '
        'style="font-size:0.56rem;color:rgba(255,255,255,0.18);text-decoration:none;">'
        + "Nguồn: "
        + str(w["source"])
        + "</a></div>"
        + "</div>"  # end card
    )
    return html
