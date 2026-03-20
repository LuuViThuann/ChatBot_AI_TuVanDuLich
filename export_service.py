"""
export_service.py — Xuất tài liệu du lịch chuyên nghiệp v3.0
Fix:
  ✅ Font tự động: thử DejaVu → Liberation → FreeSans → tải Noto Sans từ GitHub
  ✅ Không bao giờ crash vì thiếu font
  ✅ Hỗ trợ đầy đủ tiếng Việt Unicode
  ✅ Parse lịch trình + chi phí cải tiến
"""

import io, os, re, urllib.request, tempfile
from datetime import datetime

# ══════════════════════════════════════════════════════════════
# FONT RESOLVER — tìm/tải font chắc chắn có
# ══════════════════════════════════════════════════════════════

_FONT_CACHE: dict = {}  # {name: path}  — lưu sau khi resolve

_FONT_CANDIDATES = {
    # (regular, bold, italic, bolditalic)
    "dejavu": (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf",
    ),
    "liberation": (
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-BoldItalic.ttf",
    ),
    "freesans": (
        "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansOblique.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBoldOblique.ttf",
    ),
    "carlito": (
        "/usr/share/fonts/truetype/crosextra/Carlito-Regular.ttf",
        "/usr/share/fonts/truetype/crosextra/Carlito-Bold.ttf",
        "/usr/share/fonts/truetype/crosextra/Carlito-Italic.ttf",
        "/usr/share/fonts/truetype/crosextra/Carlito-BoldItalic.ttf",
    ),
}

# Fallback: tải NotoSans từ GitHub (hỗ trợ tiếng Việt tốt)
_NOTO_URLS = {
    "reg": "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSans/NotoSans-Regular.ttf",
    "bold": "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSans/NotoSans-Bold.ttf",
    "it": "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSans/NotoSans-Italic.ttf",
    "bi": "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSans/NotoSans-BoldItalic.ttf",
}

_FONT_DIR_CACHE = os.path.join(tempfile.gettempdir(), "aria_fonts")


def _download_font(url: str, dest: str) -> bool:
    """Tải font về dest. Trả về True nếu thành công."""
    try:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        if os.path.exists(dest) and os.path.getsize(dest) > 1000:
            return True
        print(f"[FONT] Downloading {os.path.basename(dest)}...")
        urllib.request.urlretrieve(url, dest)
        ok = os.path.exists(dest) and os.path.getsize(dest) > 1000
        if ok:
            print(f"[FONT] ✅ Downloaded {os.path.basename(dest)}")
        return ok
    except Exception as e:
        print(f"[FONT] ⚠️ Download failed {url}: {e}")
        return False


def _resolve_fonts() -> tuple:
    """
    Tìm fonts sẵn có trên hệ thống, hoặc tải về nếu cần.
    Trả về (reg, bold, italic, bolditalic) paths — đảm bảo tất cả tồn tại.
    """
    global _FONT_CACHE

    if _FONT_CACHE:
        return (
            _FONT_CACHE["reg"],
            _FONT_CACHE["bold"],
            _FONT_CACHE["it"],
            _FONT_CACHE["bi"],
        )

    # 1. Thử các font hệ thống theo thứ tự ưu tiên
    for name, (reg, bold, it, bi) in _FONT_CANDIDATES.items():
        if all(os.path.exists(p) for p in (reg, bold, it, bi)):
            print(f"[FONT] Using system font: {name}")
            _FONT_CACHE = {"reg": reg, "bold": bold, "it": it, "bi": bi}
            return reg, bold, it, bi

    # 2. Thử với chỉ regular + bold (dùng regular thay italic)
    for name, (reg, bold, it, bi) in _FONT_CANDIDATES.items():
        if os.path.exists(reg) and os.path.exists(bold):
            # Dùng regular thay cho italic nếu không có
            actual_it = it if os.path.exists(it) else reg
            actual_bi = bi if os.path.exists(bi) else bold
            print(
                f"[FONT] Using partial system font: {name} (it={os.path.exists(it)}, bi={os.path.exists(bi)})"
            )
            _FONT_CACHE = {"reg": reg, "bold": bold, "it": actual_it, "bi": actual_bi}
            return reg, bold, actual_it, actual_bi

    # 3. Download NotoSans
    print("[FONT] No system font found, downloading NotoSans...")
    os.makedirs(_FONT_DIR_CACHE, exist_ok=True)
    paths = {
        "reg": os.path.join(_FONT_DIR_CACHE, "NotoSans-Regular.ttf"),
        "bold": os.path.join(_FONT_DIR_CACHE, "NotoSans-Bold.ttf"),
        "it": os.path.join(_FONT_DIR_CACHE, "NotoSans-Italic.ttf"),
        "bi": os.path.join(_FONT_DIR_CACHE, "NotoSans-BoldItalic.ttf"),
    }
    success = {k: _download_font(_NOTO_URLS[k], paths[k]) for k in paths}

    if success["reg"] and success["bold"]:
        reg = paths["reg"]
        bold = paths["bold"]
        it = paths["it"] if success["it"] else reg
        bi = paths["bi"] if success["bi"] else bold
        _FONT_CACHE = {"reg": reg, "bold": bold, "it": it, "bi": bi}
        return reg, bold, it, bi

    # 4. Ultimate fallback: dùng font built-in của reportlab
    print("[FONT] ⚠️ Using reportlab built-in Helvetica (no Vietnamese)")
    _FONT_CACHE = {"reg": None, "bold": None, "it": None, "bi": None}
    return None, None, None, None


_FONTS_REGISTERED = False


def _register_fonts():
    """Register fonts một lần, thread-safe."""
    global _FONTS_REGISTERED
    if _FONTS_REGISTERED:
        return

    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfbase.pdfmetrics import registerFontFamily

    reg, bold, it, bi = _resolve_fonts()

    if reg is None:
        # Dùng Helvetica built-in (không hỗ trợ tiếng Việt nhưng không crash)
        _FONTS_REGISTERED = True
        return

    try:
        if "AriaFont" not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont("AriaFont", reg))
            pdfmetrics.registerFont(TTFont("AriaFont-B", bold))
            pdfmetrics.registerFont(TTFont("AriaFont-I", it))
            pdfmetrics.registerFont(TTFont("AriaFont-BI", bi))
            registerFontFamily(
                "AriaFont",
                normal="AriaFont",
                bold="AriaFont-B",
                italic="AriaFont-I",
                boldItalic="AriaFont-BI",
            )
            print("[FONT] ✅ AriaFont registered successfully")
        _FONTS_REGISTERED = True
    except Exception as e:
        print(f"[FONT] ❌ Registration error: {e}")
        _FONTS_REGISTERED = True  # prevent infinite retry


def _F(bold=False, italic=False) -> str:
    """Trả về tên font đã đăng ký."""
    reg, bold_p, it_p, bi_p = _resolve_fonts()
    if reg is None:
        # fallback to Helvetica
        if bold and italic:
            return "Helvetica-BoldOblique"
        if bold:
            return "Helvetica-Bold"
        if italic:
            return "Helvetica-Oblique"
        return "Helvetica"
    if bold and italic:
        return "AriaFont-BI"
    if bold:
        return "AriaFont-B"
    if italic:
        return "AriaFont-I"
    return "AriaFont"


# ══════════════════════════════════════════════════════════════
# TEXT HELPERS
# ══════════════════════════════════════════════════════════════


def _strip_md(text: str) -> str:
    text = re.sub(r"\*{1,3}(.+?)\*{1,3}", r"\1", text, flags=re.DOTALL)
    text = re.sub(r"#{1,4}\s*", "", text)
    text = re.sub(r"`(.+?)`", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", text)
    return text.strip()


def _extract_duration(text: str) -> str:
    m = re.search(r"(\d+)\s*[Nn](\d+)\s*[ĐĐđd]", text)
    if m:
        return f"{m.group(1)}N{m.group(2)}Đ"
    m = re.search(r"(\d+)\s*ngày\s*(\d+)?\s*đêm?", text, re.IGNORECASE)
    if m:
        nights = m.group(2) or str(int(m.group(1)) - 1)
        return f"{m.group(1)} ngày {nights} đêm"
    m = re.search(r"(\d+)\s*(?:days?|ngày)", text, re.IGNORECASE)
    if m:
        return f"{m.group(1)} ngày"
    return ""


def _parse_itinerary_days(text: str) -> list:
    text = re.sub(
        r"\*+\s*((?:NGÀY|Ngày|DAY)\s*\d+[^\n]*)\s*\*+", r"\1", text, flags=re.IGNORECASE
    )
    day_pat = re.compile(r"(?:NGÀY|Ngày|DAY)\s*(\d+)([^\n]*)\n", re.IGNORECASE)
    matches = list(day_pat.finditer(text))

    if not matches:
        matches2 = list(
            re.finditer(
                r"\n(?:#{1,3}\s*)?(?:Ngày|NGÀY|Day)\s*(\d+)\s*[-—:]\s*([^\n]+)",
                text,
                re.IGNORECASE,
            )
        )
        if matches2:
            days = []
            for i, m in enumerate(matches2):
                start = m.end()
                end = matches2[i + 1].start() if i + 1 < len(matches2) else len(text)
                days.append(
                    _build_day(
                        f"Ngày {m.group(1)}", m.group(2).strip(), text[start:end]
                    )
                )
            return days
        return _fallback_days(text)

    days = []
    for i, m in enumerate(matches):
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        theme = _strip_md(m.group(2).strip().lstrip("—-– ").strip())
        days.append(_build_day(f"Ngày {m.group(1)}", theme, text[start:end]))
    return days


def _build_day(day_label: str, theme: str, content: str) -> dict:
    items = []
    lines = content.split("\n")
    if not theme:
        for line in lines:
            s = line.strip()
            if s and not s.startswith(("-", "•", "*", "⏰", "🍽", "🏨", "💡")):
                theme = _strip_md(s)
                break
    for line in lines:
        line = line.rstrip()
        if not line.strip():
            continue
        if any(
            e in line
            for e in [
                "⏰",
                "🍽",
                "🏨",
                "💡",
                "🌅",
                "🌞",
                "🌆",
                "🌙",
                "🚢",
                "🎭",
                "🏖",
                "🏔",
                "🌊",
                "🚣",
                "🎣",
                "🛵",
                "🚗",
                "✈",
                "🛏",
                "🍜",
                "🍺",
            ]
        ):
            items.append({"type": "item", "text": _strip_md(line)})
        elif re.match(r"^[\-•\*]\s+", line):
            items.append({"type": "item", "text": _strip_md(line[2:].strip())})
        elif re.match(r"^\d+\.\s+", line):
            items.append(
                {"type": "item", "text": _strip_md(re.sub(r"^\d+\.\s*", "", line))}
            )
        elif re.match(r"^\s{4,}", line):
            items.append({"type": "sub", "text": _strip_md(line.strip())})
        elif line.strip():
            items.append({"type": "note", "text": _strip_md(line.strip())})
    return {"day": day_label, "theme": theme, "items": items}


def _fallback_days(text: str) -> list:
    blocks = re.split(r"\n{3,}", text.strip())
    days = []
    for idx, block in enumerate(blocks[:6], 1):
        if block.strip():
            lines = [_strip_md(l) for l in block.split("\n") if l.strip()]
            days.append(
                {
                    "day": f"Ngày {idx}",
                    "theme": lines[0] if lines else "",
                    "items": [{"type": "item", "text": l} for l in lines[1:] if l],
                }
            )
    return days


def _parse_cost_table(text: str) -> list:
    rows = []
    seen = set()
    table_lines = [
        l.strip()
        for l in text.split("\n")
        if "|" in l
        and l.strip().startswith("|")
        and not re.match(r"^\|[\s\-:]+\|", l.strip())
    ]
    for line in table_lines:
        cells = [_strip_md(c.strip()) for c in line.strip("|").split("|")]
        cells = [c for c in cells if c]
        if not cells:
            continue
        if any(
            kw in cells[0].lower()
            for kw in ["hạng mục", "category", "hang muc", "tiêu chí"]
        ):
            continue
        if all(re.match(r"^[-:]+$", c) for c in cells):
            continue
        key = cells[0]
        if key in seen:
            continue
        seen.add(key)
        row = {"category": key}
        if len(cells) > 1:
            row["budget"] = cells[1]
        if len(cells) > 2:
            row["mid"] = cells[2]
        if len(cells) > 3:
            row["luxury"] = cells[3]
        rows.append(row)
    if rows:
        return rows
    # Keyword fallback
    patterns = [
        (r"(?:vé máy bay|flight)[^\n:]*:\s*([^\n|]+)", "Vé máy bay"),
        (r"(?:lưu trú|khách sạn|hotel)[^\n:]*:\s*([^\n|]+)", "Lưu trú"),
        (r"(?:ăn uống|bữa ăn|food)[^\n:]*:\s*([^\n|]+)", "Ăn uống"),
        (r"(?:tham quan|tour|di chuyển)[^\n:]*:\s*([^\n|]+)", "Tham quan & Di chuyển"),
        (r"(?:tổng|total)[^\n:]*:\s*([^\n|]+)", "TỔNG"),
    ]
    for pattern, label in patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m and label not in seen:
            val = _strip_md(m.group(1).strip().split("\n")[0][:80])
            rows.append({"category": label, "budget": val})
            seen.add(label)
    return rows


def _extract_tips(text: str) -> list:
    tips = []
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        low = line.lower()
        if any(
            kw in low
            for kw in [
                "lưu ý",
                "cảnh báo",
                "💡",
                "tip",
                "chú ý",
                "mẹo",
                "kinh nghiệm",
                "cẩn thận",
                "khuyến nghị",
            ]
        ):
            clean = _strip_md(line)
            if 10 < len(clean) < 300:
                tips.append(clean)
    return tips[:10]


# ══════════════════════════════════════════════════════════════
# PDF — Lịch trình du lịch
# ══════════════════════════════════════════════════════════════


def export_itinerary_pdf(
    destination: str, response_text: str, duration: str = "", lang: str = "vi"
) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle,
        HRFlowable,
        KeepTogether,
    )
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_CENTER

    _register_fonts()
    if not duration:
        duration = _extract_duration(response_text)

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
    )
    PAGE_W = A4[0] - 36 * mm

    TEAL = colors.HexColor("#1a3a3a")
    TERRA = colors.HexColor("#c4845a")
    LGREY = colors.HexColor("#f0ede8")
    MGREY = colors.HexColor("#7a6e64")
    WHITE = colors.white

    def S(name, bold=False, italic=False, **kw):
        return ParagraphStyle(name, fontName=_F(bold, italic), **kw)

    sT = S(
        "title",
        bold=True,
        fontSize=22,
        textColor=WHITE,
        alignment=TA_CENTER,
        spaceAfter=3,
    )
    sSu = S(
        "sub",
        fontSize=10,
        textColor=colors.HexColor("#d4b07a"),
        alignment=TA_CENTER,
        spaceAfter=2,
    )
    sMt = S(
        "meta", fontSize=8, textColor=colors.HexColor("#90b0b0"), alignment=TA_CENTER
    )
    sDH = S("dhdr", bold=True, fontSize=11, textColor=WHITE, leftIndent=8)
    sIt = S(
        "item", fontSize=9.5, textColor=TEAL, leftIndent=12, spaceAfter=3, leading=15
    )
    sNt = S(
        "note",
        italic=True,
        fontSize=9,
        textColor=MGREY,
        leftIndent=12,
        spaceAfter=2,
        leading=13,
    )
    sSb = S(
        "sub2",
        fontSize=9,
        textColor=colors.HexColor("#2d5555"),
        leftIndent=20,
        spaceAfter=2,
        leading=13,
    )
    sTh = S("th", bold=True, fontSize=9, textColor=WHITE)
    sFt = S("foot", italic=True, fontSize=7.5, textColor=MGREY, alignment=TA_CENTER)
    sCh = S("cht", bold=True, fontSize=10, textColor=WHITE, leftIndent=8)

    story = []
    now = datetime.now().strftime("%d/%m/%Y")

    cov = Table(
        [
            [Paragraph("LỊCH TRÌNH DU LỊCH", sSu)],
            [Paragraph(destination.upper(), sT)],
            [Paragraph(duration, sSu)],
            [Spacer(1, 5)],
            [Paragraph(f"Tạo bởi Aria Travel AI  ·  {now}", sMt)],
        ],
        colWidths=[PAGE_W],
    )
    cov.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), TEAL),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 16),
                ("RIGHTPADDING", (0, 0), (-1, -1), 16),
            ]
        )
    )
    story += [cov, Spacer(1, 7 * mm)]

    days = _parse_itinerary_days(response_text)
    if not days:
        for para in response_text.split("\n\n"):
            c = _strip_md(para.strip())
            if c:
                story += [Paragraph(c, sIt), Spacer(1, 3)]
    else:
        for d in days:
            bl = []
            lbl = d["day"] + (f"  —  {d['theme']}" if d.get("theme") else "")
            hdr = Table([[Paragraph(lbl, sDH)]], colWidths=[PAGE_W])
            hdr.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), TERRA),
                        ("TOPPADDING", (0, 0), (-1, -1), 7),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                        ("LEFTPADDING", (0, 0), (-1, -1), 10),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                    ]
                )
            )
            bl += [hdr, Spacer(1, 3)]
            for item in d["items"]:
                t = item["text"]
                if not t:
                    continue
                sty = (
                    sNt
                    if item["type"] == "note"
                    else (sSb if item["type"] == "sub" else sIt)
                )
                bl.append(Paragraph(t, sty))
            bl.append(Spacer(1, 5 * mm))
            story.append(KeepTogether(bl))

    cr = _parse_cost_table(response_text)
    if cr:
        ch = Table([[Paragraph("CHI PHÍ ƯỚC TÍNH", sCh)]], colWidths=[PAGE_W])
        ch.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), TEAL),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                    ("LEFTPADDING", (0, 0), (-1, -1), 10),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ]
            )
        )
        story += [ch, Spacer(1, 4)]
        has_m = any("mid" in r or "luxury" in r for r in cr)
        if has_m:
            td = [
                [
                    Paragraph(x, sTh)
                    for x in ["Hạng mục", "Budget", "Tầm trung", "Cao cấp"]
                ]
            ]
            cw = [PAGE_W * 0.36, PAGE_W * 0.21, PAGE_W * 0.21, PAGE_W * 0.22]
        else:
            td = [[Paragraph(x, sTh) for x in ["Hạng mục", "Chi phí"]]]
            cw = [PAGE_W * 0.52, PAGE_W * 0.48]
        for r in cr:
            cat = r.get("category", "")
            tot = bool(re.search(r"tổng|total", cat, re.IGNORECASE))
            fn_b, tc = (True, TERRA) if tot else (False, TEAL)

            def _c(v, fb=fn_b, fc=tc):
                return Paragraph(v or "—", S("_", bold=fb, fontSize=9, textColor=fc))

            if has_m:
                td.append(
                    [
                        _c(cat),
                        _c(r.get("budget", "—")),
                        _c(r.get("mid", "—")),
                        _c(r.get("luxury", "—")),
                    ]
                )
            else:
                td.append([_c(cat), _c(r.get("budget", "—"))])
        ct = Table(td, colWidths=cw)
        ct_styles = [
            ("BACKGROUND", (0, 0), (-1, 0), TEAL),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LGREY]),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#ddd")),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
            ("ALIGN", (0, 0), (0, -1), "LEFT"),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ]
        for idx, r in enumerate(cr, 1):
            if re.search(r"tổng|total", r.get("category", ""), re.IGNORECASE):
                ct_styles += [
                    ("BACKGROUND", (0, idx), (-1, idx), colors.HexColor("#fff3e8")),
                    ("FONTNAME", (0, idx), (-1, idx), _F(bold=True)),
                ]
        ct.setStyle(TableStyle(ct_styles))
        story += [ct, Spacer(1, 6 * mm)]

    story += [
        HRFlowable(width=PAGE_W, color=colors.HexColor("#e8ddd0"), thickness=0.5),
        Spacer(1, 3),
        Paragraph(
            f"Tạo bởi Aria Travel AI  ·  {now}  ·  Thông tin mang tính chất tham khảo",
            sFt,
        ),
    ]
    doc.build(story)
    buf.seek(0)
    return buf.read()


# ══════════════════════════════════════════════════════════════
# PDF — Travel Plan Pro
# ══════════════════════════════════════════════════════════════


def export_travel_plan_pdf(
    destination: str, response_text: str, duration: str = "", lang: str = "vi"
) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        Table,
        TableStyle,
        HRFlowable,
        KeepTogether,
    )
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_CENTER

    _register_fonts()
    if not duration:
        duration = _extract_duration(response_text)

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
    )
    PAGE_W = A4[0] - 32 * mm

    TEAL = colors.HexColor("#1a3a3a")
    TERRA = colors.HexColor("#c4845a")
    ACC = colors.HexColor("#2d5555")
    GOLDC = colors.HexColor("#8B6914")
    LGREY = colors.HexColor("#f0ede8")
    MGREY = colors.HexColor("#7a6e64")
    WHITE = colors.white

    def S(n, bold=False, italic=False, **kw):
        return ParagraphStyle(n, fontName=_F(bold, italic), **kw)

    sT = S(
        "cT", bold=True, fontSize=20, textColor=WHITE, alignment=TA_CENTER, spaceAfter=2
    )
    sS = S("cS", fontSize=10, textColor=colors.HexColor("#d4b07a"), alignment=TA_CENTER)
    sM = S(
        "cM",
        italic=True,
        fontSize=8,
        textColor=colors.HexColor("#90b0b0"),
        alignment=TA_CENTER,
    )
    sSc = S("sc", bold=True, fontSize=11, textColor=WHITE, leftIndent=8)
    sIK = S("ik", bold=True, fontSize=9, textColor=MGREY)
    sIV = S("iv", fontSize=9, textColor=TEAL)
    sDH = S("dh", bold=True, fontSize=10, textColor=WHITE, leftIndent=6)
    sIt = S("it", fontSize=9.5, textColor=TEAL, leftIndent=10, spaceAfter=3, leading=15)
    sNt = S(
        "nt",
        italic=True,
        fontSize=9,
        textColor=MGREY,
        leftIndent=10,
        spaceAfter=2,
        leading=13,
    )
    sSb = S("sb", fontSize=9, textColor=ACC, leftIndent=18, spaceAfter=2, leading=13)
    sTh = S("th", bold=True, fontSize=9, textColor=WHITE)
    sTD = S("td", fontSize=9, textColor=TEAL)
    sTot = S("tot", bold=True, fontSize=9, textColor=TERRA)
    sTip = S(
        "tip",
        italic=True,
        fontSize=9,
        textColor=MGREY,
        leftIndent=8,
        spaceAfter=2,
        leading=13,
    )
    sFt = S("ft", italic=True, fontSize=7, textColor=MGREY, alignment=TA_CENTER)

    story = []
    now = datetime.now().strftime("%d/%m/%Y")

    cov = Table(
        [
            [Paragraph("KẾ HOẠCH DU LỊCH HOÀN CHỈNH", sS)],
            [Paragraph(destination.upper(), sT)],
            [Paragraph(duration or "Theo kế hoạch", sS)],
            [Spacer(1, 6)],
            [Paragraph(f"Aria Travel AI  ·  Travel Plan Pro  ·  {now}", sM)],
        ],
        colWidths=[PAGE_W],
    )
    cov.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), TEAL),
                ("TOPPADDING", (0, 0), (-1, -1), 12),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 20),
                ("RIGHTPADDING", (0, 0), (-1, -1), 20),
            ]
        )
    )
    story += [cov, Spacer(1, 7 * mm)]

    def _bar(title, color=ACC):
        t = Table([[Paragraph(title, sSc)]], colWidths=[PAGE_W])
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), color),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LEFTPADDING", (0, 0), (-1, -1), 10),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ]
            )
        )
        return t

    story += [_bar("1. THÔNG TIN CHUYẾN ĐI", TEAL), Spacer(1, 4)]
    info = Table(
        [
            [Paragraph("Điểm đến", sIK), Paragraph(destination, sIV)],
            [Paragraph("Thời gian", sIK), Paragraph(duration or "Theo kế hoạch", sIV)],
            [Paragraph("Tạo ngày", sIK), Paragraph(now, sIV)],
            [Paragraph("Nguồn", sIK), Paragraph("Aria Travel AI", sIV)],
        ],
        colWidths=[PAGE_W * 0.28, PAGE_W * 0.72],
    )
    info.setStyle(
        TableStyle(
            [
                ("ROWBACKGROUNDS", (0, 0), (-1, -1), [WHITE, LGREY]),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#e8ddd0")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story += [info, Spacer(1, 5 * mm)]

    story += [_bar("2. LỊCH TRÌNH CHI TIẾT", TERRA), Spacer(1, 4)]
    days = _parse_itinerary_days(response_text)
    if not days:
        for para in response_text.split("\n\n"):
            c = _strip_md(para.strip())
            if c:
                story.append(Paragraph(c, sIt))
    else:
        for d in days:
            bl = []
            lbl = d["day"] + (f"  —  {d['theme']}" if d.get("theme") else "")
            hdr = Table([[Paragraph(lbl, sDH)]], colWidths=[PAGE_W])
            hdr.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), ACC),
                        ("TOPPADDING", (0, 0), (-1, -1), 5),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                        ("LEFTPADDING", (0, 0), (-1, -1), 10),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                    ]
                )
            )
            bl += [hdr, Spacer(1, 2)]
            for item in d["items"]:
                t = item["text"]
                if not t:
                    continue
                sty = (
                    sNt
                    if item["type"] == "note"
                    else (sSb if item["type"] == "sub" else sIt)
                )
                bl.append(Paragraph(t, sty))
            bl.append(Spacer(1, 4 * mm))
            story.append(KeepTogether(bl))

    cr = _parse_cost_table(response_text)
    if cr:
        story += [_bar("3. BẢNG CHI PHÍ DỰ KIẾN", GOLDC), Spacer(1, 4)]
        has_m = any("mid" in r or "luxury" in r for r in cr)
        if has_m:
            td = [
                [
                    Paragraph(x, sTh)
                    for x in ["Hạng mục", "Budget", "Tầm trung", "Cao cấp"]
                ]
            ]
            cw = [PAGE_W * 0.36, PAGE_W * 0.21, PAGE_W * 0.21, PAGE_W * 0.22]
        else:
            td = [[Paragraph(x, sTh) for x in ["Hạng mục", "Chi phí ước tính"]]]
            cw = [PAGE_W * 0.5, PAGE_W * 0.5]
        for r in cr:
            cat = r.get("category", "")
            tot = bool(re.search(r"tổng|total", cat, re.IGNORECASE))
            sty = sTot if tot else sTD

            def _c(v, s=sty):
                return Paragraph(v or "—", s)

            if has_m:
                td.append(
                    [
                        _c(cat),
                        _c(r.get("budget", "—")),
                        _c(r.get("mid", "—")),
                        _c(r.get("luxury", "—")),
                    ]
                )
            else:
                td.append([_c(cat), _c(r.get("budget", "—"))])
        ct = Table(td, colWidths=cw)
        cts = [
            ("BACKGROUND", (0, 0), (-1, 0), TEAL),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LGREY]),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#ddd")),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
            ("ALIGN", (0, 0), (0, -1), "LEFT"),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ]
        for idx, r in enumerate(cr, 1):
            if re.search(r"tổng|total", r.get("category", ""), re.IGNORECASE):
                cts += [
                    ("BACKGROUND", (0, idx), (-1, idx), colors.HexColor("#fff3e8")),
                    ("FONTNAME", (0, idx), (-1, idx), _F(bold=True)),
                ]
        ct.setStyle(TableStyle(cts))
        story += [ct, Spacer(1, 5 * mm)]

    tips = _extract_tips(response_text)
    if tips:
        story += [
            _bar("4. LƯU Ý & MẸO DU LỊCH", colors.HexColor("#3d6e6e")),
            Spacer(1, 4),
        ]
        for tip in tips:
            story.append(Paragraph(f"• {tip}", sTip))
        story.append(Spacer(1, 5 * mm))

    story += [
        HRFlowable(width=PAGE_W, color=colors.HexColor("#e8ddd0"), thickness=0.5),
        Spacer(1, 3),
        Paragraph(
            f"Tạo bởi Aria Travel AI  ·  {now}  ·  Thông tin mang tính chất tham khảo",
            sFt,
        ),
    ]
    doc.build(story)
    buf.seek(0)
    return buf.read()


# ══════════════════════════════════════════════════════════════
# DOCX — Lịch trình Word
# ══════════════════════════════════════════════════════════════


def export_itinerary_docx(
    destination: str, response_text: str, duration: str = "", lang: str = "vi"
) -> bytes:
    from docx import Document
    from docx.shared import Pt, RGBColor, Cm
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    if not duration:
        duration = _extract_duration(response_text)

    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Cm(2)
        sec.bottom_margin = Cm(2)
        sec.left_margin = Cm(2.5)
        sec.right_margin = Cm(2.5)

    def _rgb(h):
        h = h.lstrip("#")
        return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))

    TEAL = _rgb("1a3a3a")
    TERRA = _rgb("c4845a")
    GOLD = _rgb("b8965a")
    GREY = _rgb("7a6e64")
    TEAL2 = _rgb("2d5555")
    WHITE = _rgb("FFFFFF")

    def _shade_para(para, fill):
        pPr = para._p.get_or_add_pPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), fill.lstrip("#"))
        pPr.append(shd)

    def _shade_cell(cell, fill):
        tcPr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), fill.lstrip("#"))
        tcPr.append(shd)

    def _para(
        text,
        bold=False,
        italic=False,
        size=10,
        color=None,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        indent=0,
        sb=0,
        sa=4,
        bg=None,
    ):
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.left_indent = Cm(indent)
        p.paragraph_format.space_before = Pt(sb)
        p.paragraph_format.space_after = Pt(sa)
        if bg:
            _shade_para(p, bg)
        run = p.add_run(text)
        run.bold = bold
        run.italic = italic
        run.font.name = "Arial"  # Word built-in, supports Vietnamese
        run.font.size = Pt(size)
        if color:
            run.font.color.rgb = color
        return p

    now = datetime.now().strftime("%d/%m/%Y")
    _para(
        f"LỊCH TRÌNH DU LỊCH — {destination.upper()}",
        bold=True,
        size=18,
        color=WHITE,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        bg="1a3a3a",
        sb=8,
        sa=8,
    )
    if duration:
        _para(
            f"{duration}  ·  Tạo bởi Aria Travel AI  ·  {now}",
            italic=True,
            size=10,
            color=GOLD,
            align=WD_ALIGN_PARAGRAPH.CENTER,
            sa=12,
        )
    doc.add_paragraph()

    days = _parse_itinerary_days(response_text)
    if not days:
        _para(_strip_md(response_text[:4000]), size=10, color=TEAL)
    else:
        for d in days:
            lbl = d["day"] + (f"  —  {d['theme']}" if d.get("theme") else "")
            _para(lbl, bold=True, size=11, color=WHITE, bg="c4845a", sb=8, sa=4)
            for item in d["items"]:
                t = item["text"]
                if not t:
                    continue
                if item["type"] == "note":
                    _para(t, italic=True, size=9.5, color=GREY, indent=0.6, sa=2)
                elif item["type"] == "sub":
                    _para(t, size=9.5, color=TEAL2, indent=1.2, sa=2)
                else:
                    _para(t, size=10, color=TEAL, indent=0.6, sa=3)
            doc.add_paragraph()

    cr = _parse_cost_table(response_text)
    if cr:
        _para(
            "BẢNG CHI PHÍ DỰ KIẾN",
            bold=True,
            size=12,
            color=WHITE,
            bg="1a3a3a",
            sb=10,
            sa=6,
        )
        has_m = any("mid" in r or "luxury" in r for r in cr)
        n = 4 if has_m else 2
        table = doc.add_table(rows=1 + len(cr), cols=n)
        table.style = "Table Grid"
        hdrs = (
            ["Hạng mục", "Budget", "Tầm trung", "Cao cấp"]
            if has_m
            else ["Hạng mục", "Chi phí ước tính"]
        )
        for i, h in enumerate(hdrs[:n]):
            c = table.rows[0].cells[i]
            c.text = h
            _shade_cell(c, "1a3a3a")
            r = c.paragraphs[0].runs[0]
            r.bold = True
            r.font.color.rgb = WHITE
            r.font.name = "Arial"
            r.font.size = Pt(9)
        for ridx, row in enumerate(cr, 1):
            tot = bool(re.search(r"tổng|total", row.get("category", ""), re.IGNORECASE))
            bg = "fff3e8" if tot else ("f0ede8" if ridx % 2 == 0 else "FFFFFF")
            vals = [row.get("category", "")]
            if has_m:
                vals += [
                    row.get("budget", "—"),
                    row.get("mid", "—"),
                    row.get("luxury", "—"),
                ]
            else:
                vals += [row.get("budget", "—")]
            for i, v in enumerate(vals[:n]):
                cl = table.rows[ridx].cells[i]
                cl.text = v
                _shade_cell(cl, bg)
                if cl.paragraphs[0].runs:
                    rn = cl.paragraphs[0].runs[0]
                    rn.bold = tot
                    rn.font.name = "Arial"
                    rn.font.size = Pt(9)
                    if tot:
                        rn.font.color.rgb = TERRA
        doc.add_paragraph()

    tips = _extract_tips(response_text)
    if tips:
        _para(
            "LƯU Ý & MẸO DU LỊCH",
            bold=True,
            size=11,
            color=WHITE,
            bg="2d5555",
            sb=8,
            sa=6,
        )
        for tip in tips:
            _para(f"• {tip}", italic=True, size=9.5, color=GREY, indent=0.4, sa=3)
        doc.add_paragraph()

    _para(
        f"Tạo bởi Aria Travel AI  ·  {now}  ·  Thông tin mang tính chất tham khảo",
        italic=True,
        size=8,
        color=GREY,
        align=WD_ALIGN_PARAGRAPH.CENTER,
    )

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.read()


# ══════════════════════════════════════════════════════════════
# XLSX — Bảng chi phí
# ══════════════════════════════════════════════════════════════


def export_cost_excel(
    destination: str, response_text: str, duration: str = "", lang: str = "vi"
) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    if not duration:
        duration = _extract_duration(response_text)

    wb = Workbook()
    ws = wb.active
    ws.title = f"Chi phí - {destination[:18]}"

    def _fill(c):
        return PatternFill("solid", fgColor=c)

    def _font(bold=False, color="1a3a3a", size=10, italic=False):
        return Font(bold=bold, color=color, size=size, italic=italic, name="Calibri")

    def _border():
        s = Side(style="thin", color="e0d8d0")
        return Border(left=s, right=s, top=s, bottom=s)

    def _align(h="left", v="center", wrap=False):
        return Alignment(horizontal=h, vertical=v, wrap_text=wrap)

    now = datetime.now().strftime("%d/%m/%Y")

    ws.merge_cells("A1:G1")
    ws["A1"] = f"BẢNG CHI PHÍ DU LỊCH — {destination.upper()}"
    ws["A1"].font = _font(bold=True, color="FFFFFF", size=14)
    ws["A1"].fill = _fill("1a3a3a")
    ws["A1"].alignment = _align("center")
    ws.row_dimensions[1].height = 38

    ws.merge_cells("A2:G2")
    ws["A2"] = f"{duration}  ·  Tạo bởi Aria Travel AI  ·  {now}"
    ws["A2"].font = _font(italic=True, color="b8965a", size=9)
    ws["A2"].fill = _fill("1a3a3a")
    ws["A2"].alignment = _align("center")
    ws.row_dimensions[2].height = 22

    ws.append([])
    hdrs = [
        "Hạng mục",
        "Mô tả",
        "Budget (VNĐ)",
        "Tầm trung (VNĐ)",
        "Cao cấp (VNĐ)",
        "Ghi chú",
        "",
    ]
    ws.append(hdrs)
    for ci in range(1, 7):
        cell = ws.cell(4, ci)
        cell.font = _font(bold=True, color="FFFFFF", size=10)
        cell.fill = _fill("c4845a")
        cell.alignment = _align("center")
        cell.border = _border()
    ws.row_dimensions[4].height = 26

    cr = _parse_cost_table(response_text)
    DATA_START = 5
    DEFAULTS = [
        ("Vé máy bay khứ hồi", "Cả hai chiều"),
        ("Khách sạn / Homestay", "Chi phí lưu trú / đêm"),
        ("Ăn uống", "3 bữa / ngày"),
        ("Tham quan / Vé vào cửa", "Các điểm tham quan"),
        ("Di chuyển nội địa", "Xe máy, taxi, xe ôm"),
        ("Mua sắm / Quà tặng", "Đặc sản, hàng lưu niệm"),
        ("Dự phòng", "Chi phí phát sinh"),
    ]

    if cr:
        for ridx, row in enumerate(cr):
            r = DATA_START + ridx
            cat = row.get("category", "")
            bud = row.get("budget", "")
            mid = row.get("mid", "")
            lux = row.get("luxury", "")
            tot = bool(re.search(r"tổng|total", cat, re.IGNORECASE))
            bg = "fff3e8" if tot else ("f0ede8" if ridx % 2 == 0 else "FFFFFF")
            for ci, v in enumerate([cat, "", bud, mid, lux, ""], 1):
                cell = ws.cell(r, ci, v)
                cell.fill = _fill(bg)
                cell.border = _border()
                cell.alignment = _align("center" if ci > 1 else "left", wrap=(ci == 1))
                cell.font = _font(
                    bold=tot, color=("c4845a" if tot else "1a3a3a"), size=9.5
                )
        data_end = DATA_START + len(cr) - 1
        total_row = data_end
    else:
        for ridx, (cat, desc) in enumerate(DEFAULTS):
            r = DATA_START + ridx
            ws.cell(r, 1, cat)
            ws.cell(r, 2, desc)
            ws.cell(r, 3, 0)
            ws.cell(r, 4, 0)
            ws.cell(r, 5, 0)
            ws.cell(r, 6, "")
            bg = "f0ede8" if ridx % 2 == 0 else "FFFFFF"
            for ci in range(1, 7):
                cell = ws.cell(r, ci)
                cell.fill = _fill(bg)
                cell.border = _border()
                cell.alignment = _align("center" if ci > 1 else "left")
                cell.font = _font(size=9.5)
                if ci in (3, 4, 5):
                    cell.number_format = "#,##0"
        data_end = DATA_START + len(DEFAULTS) - 1
        tr = data_end + 1
        ws.cell(tr, 1, "TỔNG CHI PHÍ")
        for ci in (3, 4, 5):
            col = get_column_letter(ci)
            ws.cell(tr, ci, f"=SUM({col}{DATA_START}:{col}{data_end})")
            ws.cell(tr, ci).number_format = "#,##0"
        for ci in range(1, 7):
            cell = ws.cell(tr, ci)
            cell.fill = _fill("fff3e8")
            cell.border = _border()
            cell.font = _font(bold=True, color="c4845a", size=11)
            cell.alignment = _align("center" if ci > 1 else "left")
        ws.row_dimensions[tr].height = 26
        total_row = tr

    ns = total_row + 2
    ws.merge_cells(f"A{ns}:G{ns}")
    ws.cell(ns, 1, "GHI CHÚ & LƯU Ý")
    ws.cell(ns, 1).font = _font(bold=True, color="FFFFFF", size=10)
    ws.cell(ns, 1).fill = _fill("2d5555")
    ws.cell(ns, 1).alignment = _align("left")
    ws.row_dimensions[ns].height = 24

    for nidx, note in enumerate(
        [
            "• Chi phí trên là ước tính tham khảo, có thể thay đổi theo mùa và nhà cung cấp.",
            "• Nên đặt phòng và vé sớm ít nhất 2–4 tuần để có giá tốt nhất.",
            "• Đối với Budget: tìm Grab / xe ôm / hostel thay vì taxi / khách sạn.",
            "• Tổng chi phí chưa bao gồm bảo hiểm du lịch (~100–200k/chuyến).",
            f"• Điểm đến: {destination}  |  Thời gian: {duration or 'Chưa xác định'}",
        ]
    ):
        nr = ns + 1 + nidx
        ws.merge_cells(f"A{nr}:G{nr}")
        ws.cell(nr, 1, note)
        ws.cell(nr, 1).font = _font(size=9, italic=True, color="555555")
        ws.cell(nr, 1).alignment = _align("left", wrap=True)
        ws.row_dimensions[nr].height = 18

    for ci, w in enumerate([30, 28, 20, 20, 20, 22, 0], 1):
        if w:
            ws.column_dimensions[get_column_letter(ci)].width = w
    ws.freeze_panes = "A5"

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.read()
