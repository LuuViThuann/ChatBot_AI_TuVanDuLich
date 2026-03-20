"""
data_processing.py — Xử lý dữ liệu du lịch từ nhiều CSV files.
Version 3.0 — Enhanced Vietnamese destination support + comprehensive Q&A generation
"""
import os, warnings
import pandas as pd
import numpy as np
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import LabelEncoder

warnings.filterwarnings("ignore")

from config import (
    DATA_FILES, ARTIFACTS_DIR,
    TFIDF_MATRIX_PATH, TFIDF_VECTORIZER_PATH,
    EMBEDDING_CACHE_PATH, LABEL_ENCODER_PATH,
    EMBEDDING_MODEL
)

os.makedirs(ARTIFACTS_DIR, exist_ok=True)


# ══════════════════════════════════════════════════════
# DESTINATION & CATEGORY KEYWORDS (Enhanced Vietnamese)
# ══════════════════════════════════════════════════════
DESTINATION_KEYWORDS = [
    # Vietnam cities - comprehensive
    ("can tho", "Can Tho"), ("cần thơ", "Can Tho"),
    ("da lat", "Da Lat"), ("dalat", "Da Lat"), ("đà lạt", "Da Lat"),
    ("ha long", "Ha Long"), ("hạ long", "Ha Long"), ("halong", "Ha Long"),
    ("ha noi", "Hanoi"), ("hanoi", "Hanoi"), ("hà nội", "Hanoi"),
    ("hoi an", "Hoi An"), ("hội an", "Hoi An"),
    ("ho chi minh", "Ho Chi Minh City"), ("saigon", "Ho Chi Minh City"),
    ("hcm", "Ho Chi Minh City"), ("sài gòn", "Ho Chi Minh City"),
    ("hue", "Hue"), ("huế", "Hue"),
    ("mui ne", "Mui Ne"), ("mũi né", "Mui Ne"),
    ("nha trang", "Nha Trang"), ("nha trang", "Nha Trang"),
    ("phu quoc", "Phu Quoc"), ("phú quốc", "Phu Quoc"),
    ("sapa", "Sa Pa"), ("sa pa", "Sa Pa"), ("sapa", "Sa Pa"),
    ("vung tau", "Vung Tau"), ("vũng tàu", "Vung Tau"),
    ("da nang", "Da Nang"), ("danang", "Da Nang"), ("đà nẵng", "Da Nang"),
    ("phan thiet", "Phan Thiet"), ("phan thiết", "Phan Thiet"),
    ("quy nhon", "Quy Nhon"), ("quy nhơn", "Quy Nhon"),
    ("viet nam", "Vietnam"), ("vietnam", "Vietnam"), ("việt nam", "Vietnam"),
    # International
    ("thailand", "Thailand"), ("bangkok", "Bangkok"),
    ("japan", "Japan"), ("tokyo", "Tokyo"), ("osaka", "Osaka"),
    ("korea", "South Korea"), ("seoul", "Seoul"),
    ("singapore", "Singapore"),
    ("malaysia", "Malaysia"), ("kuala lumpur", "Kuala Lumpur"),
    ("indonesia", "Indonesia"), ("bali", "Bali"),
    ("france", "France"), ("paris", "Paris"),
    ("italy", "Italy"), ("rome", "Rome"),
    ("usa", "United States"), ("america", "United States"),
    ("india", "India"), ("delhi", "Delhi"),
    ("philippines", "Philippines"), ("manila", "Manila"),
    ("cambodia", "Cambodia"), ("angkor", "Siem Reap"),
]

CATEGORY_KEYWORDS = [
    ("historical site", "Historical Site"), ("di tích", "Historical Site"),
    ("world heritage", "World Heritage"), ("di sản", "World Heritage"),
    ("national park", "National Park"), ("vườn quốc gia", "National Park"),
    ("amusement park", "Amusement Park"),
    ("theme park", "Theme Park"),
    ("shopping mall", "Shopping Mall"), ("trung tâm mua sắm", "Shopping Mall"),
    ("night market", "Night Market"), ("chợ đêm", "Night Market"),
    ("street food", "Street Food"), ("ẩm thực đường phố", "Street Food"),
    ("local market", "Local Market"), ("chợ", "Local Market"),
    ("beach", "Beach"), ("bãi biển", "Beach"),
    ("mountain", "Mountain"), ("núi", "Mountain"),
    ("city", "City"), ("thành phố", "City"),
    ("temple", "Temple"), ("chùa", "Temple"), ("đền", "Temple"),
    ("pagoda", "Temple"),
    ("museum", "Museum"), ("bảo tàng", "Museum"),
    ("palace", "Palace"), ("cung điện", "Palace"),
    ("fortress", "Fortress"), ("thành", "Fortress"),
    ("cave", "Cave"), ("hang", "Cave"),
    ("waterfall", "Waterfall"), ("thác", "Waterfall"),
    ("lake", "Lake"), ("hồ", "Lake"),
    ("river", "River"), ("sông", "River"),
    ("island", "Island"), ("đảo", "Island"),
    ("park", "Park"), ("công viên", "Park"),
    ("resort", "Resort"), ("khu nghỉ dưỡng", "Resort"),
    ("hotel", "Hotel"), ("khách sạn", "Hotel"),
    ("restaurant", "Restaurant"), ("nhà hàng", "Restaurant"),
    ("market", "Market"),
]

# ══════════════════════════════════════════════════════
# COMPREHENSIVE VIETNAM TRAVEL KNOWLEDGE BASE
# ══════════════════════════════════════════════════════
VIETNAM_TRAVEL_KB = {
    "Da Lat": {
        "overview": "Đà Lạt là thành phố nghỉ dưỡng nổi tiếng ở Tây Nguyên, nằm ở độ cao 1.500m, được mệnh danh là 'Thành phố ngàn hoa', 'Paris của Việt Nam'. Khí hậu mát mẻ quanh năm, nhiệt độ trung bình 18-25°C, thích hợp cho du lịch và nghỉ dưỡng.",
        "best_time": "Thời điểm tốt nhất để đến Đà Lạt là tháng 12 đến tháng 3 (mùa khô, ít mưa, hoa nở rực rỡ). Tránh tháng 7-9 vì mùa mưa nhiều.",
        "cost": "Chi phí trung bình 1-2 triệu/người/ngày (budget). Khách sạn 3-5 sao: 500k-2 triệu/đêm. Homestay: 150-400k/đêm. Bữa ăn: 50-200k/người. Thuê xe máy: 100-150k/ngày.",
        "accommodation": "Các khu vực nên ở: Trung tâm thành phố (gần chợ Đà Lạt), khu Hoa Hồng (yên tĩnh), đường Phan Đình Phùng (nhiều homestay). Nổi bật: Ana Mandara Villas, Dalat Palace, TTC Resort Premium.",
        "food": "Đặc sản nổi tiếng: Bánh mì Đà Lạt, bánh tráng nướng, sữa đậu nành nóng, rau củ quả tươi, dâu tây, artichoke (atiso), nem nướng Đà Lạt, phở khô, bánh crepe. Khu ẩm thực: chợ đêm Đà Lạt, đường Phan Đình Phùng.",
        "checkin": "Top địa điểm check-in: Đồi chè Cầu Đất, vườn hoa thành phố, Đà Lạt Milk Farm, hầm rượu Đà Lạt, Thiền viện Trúc Lâm, hồ Xuân Hương, thung lũng Vàng, cáp treo Đà Lạt, dinh Bảo Đại, làng Cù Lần.",
        "tips": "Lưu ý: Mang theo áo ấm vì buổi tối lạnh. Thuê xe máy để di chuyển linh hoạt. Đặt vé cáp treo trước dịp lễ. Thời gian di chuyển từ TP.HCM: 6-7 giờ xe khách, 45 phút bay.",
        "comparison": "So với Mộc Châu: Đà Lạt có cơ sở hạ tầng tốt hơn, nhiều lựa chọn ăn uống hơn. So với Sa Pa: Đà Lạt ấm hơn, dễ tiếp cận hơn, phù hợp gia đình."
    },
    "Can Tho": {
        "overview": "Cần Thơ là 'Thủ đô miền Tây', trung tâm của đồng bằng sông Cửu Long. Nổi tiếng với chợ nổi Cái Răng, vườn trái cây, ruộng lúa bát ngát và văn hóa sông nước độc đáo.",
        "best_time": "Tháng 11 đến tháng 4 (mùa khô) là thời điểm tốt nhất. Đặc biệt tháng 12-2 thời tiết mát mẻ dễ chịu. Tránh mùa lũ tháng 9-10.",
        "cost": "Chi phí 800k-1.5 triệu/người/ngày. Khách sạn: 300k-800k/đêm. Ăn uống đặc sản miền Tây: 50-150k/bữa. Thuê xuồng thăm chợ nổi: 200-400k. Tour miệt vườn nửa ngày: 200-350k.",
        "accommodation": "Trung tâm thành phố (gần bến Ninh Kiều, chợ Cần Thơ). Khách sạn nổi bật: Vinpearl Hotel Cần Thơ, Mường Thanh, Avatar, các homestay ven sông.",
        "food": "Đặc sản: bánh xèo miền Tây, lẩu mắm, cá lóc nướng trui, bún nước lèo, bánh cống, nem nướng, hủ tiếu, trái cây nhiệt đới tươi. Ăn tại chợ nổi sáng sớm là trải nghiệm đặc biệt.",
        "checkin": "Chợ nổi Cái Răng (5-7h sáng), bến Ninh Kiều về đêm, Làng du lịch Mỹ Khánh, vườn trái cây Phong Điền, cồn Sơn, cầu Cần Thơ, Bình Thủy cổ tự, đình Bình Thủy.",
        "tips": "Lưu ý: Đi chợ nổi phải dậy sớm 5h sáng. Mặc cả khi mua đồ ở chợ. Cẩn thận với thức ăn đường phố không đảm bảo vệ sinh. Thời gian di chuyển từ TP.HCM: 3-4 giờ xe khách.",
        "comparison": "So với Đà Lạt: Cần Thơ nóng hơn, thiên về văn hóa sông nước. So với Phú Quốc: Cần Thơ phù hợp khám phá văn hóa, ẩm thực hơn nghỉ dưỡng biển."
    },
    "Ha Long": {
        "overview": "Vịnh Hạ Long là Di sản Thiên nhiên Thế giới UNESCO, nằm ở tỉnh Quảng Ninh. Nổi tiếng với hơn 1.600 hòn đảo đá vôi kỳ vĩ, hang động tuyệt đẹp và làng chài nổi độc đáo.",
        "best_time": "Tháng 10 đến tháng 4 là tốt nhất (mùa khô, trời quang). Tháng 4-6 đẹp nhất, trời xanh ít sương mù. Tránh tháng 7-9 (bão, mưa nhiều).",
        "cost": "Tour du thuyền ngủ đêm: 1.5-5 triệu/người (2 ngày 1 đêm). Khách sạn Hạ Long: 400k-2 triệu/đêm. Ăn hải sản tươi: 200-500k/bữa. Vé cáp treo Sun World: 350k/người.",
        "accommodation": "Thành phố Hạ Long (tiện nghi, gần Sun World). Du thuyền ngủ đêm trên vịnh (trải nghiệm đặc biệt). Nổi bật: Vinpearl Resort Hạ Long, FLC Hạ Long.",
        "food": "Hải sản tươi sống: tôm hùm, cua, mực, ốc. Bánh cuốn Hạ Long, nem chua rán, chả mực Hạ Long. Khu hải sản: bến phà Bãi Cháy, chợ Hạ Long.",
        "checkin": "Hang Thiên Cung, hang Đầu Gỗ, đảo Ti Tốp, hang Sửng Sốt, làng chài Cửa Vạn, đảo Tuần Châu, Sun World Hạ Long Park, cáp treo Hòn Gai.",
        "tips": "Nên đặt tour du thuyền uy tín qua công ty lữ hành. Mang áo mưa nhỏ. Kiểm tra thời tiết trước khi đi. Đặt trước vào mùa cao điểm (hè, lễ). Từ Hà Nội: 3-4 giờ xe khách.",
        "comparison": "So với Phú Quốc: Hạ Long thiên về hang động, cảnh quan đá vôi. Phú Quốc có bãi biển đẹp hơn. So với Vịnh Lan Hạ: Hạ Long náo nhiệt hơn, Lan Hạ yên tĩnh hơn."
    },
    "Hoi An": {
        "overview": "Hội An là phố cổ hơn 400 năm tuổi, Di sản Văn hóa Thế giới UNESCO tại Quảng Nam. Nổi tiếng với kiến trúc cổ độc đáo, đèn lồng, may mặc, ẩm thực phong phú và bãi biển Cửa Đại.",
        "best_time": "Tháng 2 đến tháng 7 là tốt nhất. Tháng 2-4 đẹp nhất, ít mưa. Tháng 11-12 mùa mưa, có thể ngập lụt.",
        "cost": "800k-2 triệu/người/ngày. Vé tham quan phố cổ: 120k (5 điểm). Khách sạn: 400k-1.5 triệu/đêm. May áo dài: 300k-1 triệu. Thuê xe đạp: 50-100k/ngày.",
        "accommodation": "Ở trong phố cổ để đi bộ tham quan. Hoặc ở gần bãi biển Cửa Đại, An Bàng. Nổi bật: Victoria Hội An, La Siesta Resort, Anantara.",
        "food": "Đặc sản: cao lầu Hội An, mì Quảng, bánh mì Phượng (nổi tiếng nhất), cơm gà Hội An, hoành thánh. Ăn tại chợ Hội An rất rẻ và ngon.",
        "checkin": "Phố cổ Hội An ban đêm (đèn lồng), chùa Cầu Nhật Bản, làng rau Trà Quế, làng gốm Thanh Hà, bãi biển An Bàng, Cửa Đại, đảo Cù Lao Chàm.",
        "tips": "Đi bộ hoặc xe đạp trong phố cổ. Mặc cả khi may đo. Đặt bánh mì Phượng sớm vì hay hết sớm. Tránh mùa lũ. Từ Đà Nẵng: 30 phút xe.",
        "comparison": "So với Huế: Hội An hiện đại hơn, nhiều dịch vụ du lịch hơn. Huế có nhiều di tích lịch sử cung đình hơn. So với Đà Nẵng: Hội An yên tĩnh và mang tính văn hóa hơn."
    },
    "Phu Quoc": {
        "overview": "Phú Quốc là đảo lớn nhất Việt Nam tại tỉnh Kiên Giang, được mệnh danh 'Đảo Ngọc'. Nổi tiếng với bãi biển cát trắng, nước trong xanh, rừng nguyên sinh và Vinpearl Safari.",
        "best_time": "Tháng 11 đến tháng 4 (mùa khô). Đẹp nhất tháng 12-3. Tránh tháng 6-9 mùa mưa, biển động.",
        "cost": "2-4 triệu/người/ngày (trung bình). Khách sạn resort 4-5 sao: 1.5-5 triệu/đêm. Vé máy bay từ HCM: 500k-1.5 triệu. Hải sản tươi: 300-800k/bữa. Thuê xe máy: 120-150k/ngày.",
        "accommodation": "Bãi Trường (bãi biển dài đẹp nhất), Bãi Kem (resort cao cấp), thị trấn Dương Đông (tiện nghi mua sắm). Nổi bật: Vinpearl, JW Marriott, InterContinental Phú Quốc.",
        "food": "Hải sản cực tươi: cua Hàm Ninh, ghẹ, tôm hùm, bào ngư. Nước mắm Phú Quốc (nổi tiếng nhất VN). Bánh tét lá cẩm, bún quậy Phú Quốc. Chợ đêm Phú Quốc đa dạng.",
        "checkin": "Vinpearl Land, Vinpearl Safari, bãi Sao, bãi Dài, suối Tranh, nhà tù Phú Quốc, làng chài Hàm Ninh, Sunset Town, Bà Nà của miền Nam.",
        "tips": "Đặt resort sớm vào mùa cao điểm. Thương lượng giá hải sản. Tránh bão tháng 7-9. Di chuyển: bay từ HCM 45 phút, phà từ Hà Tiên 1 tiếng.",
        "comparison": "So với Đà Nẵng/Hội An: Phú Quốc đắt hơn nhưng biển đẹp hơn. So với Nha Trang: Phú Quốc hoang sơ hơn, ít đông đúc hơn (ngoại trừ mùa hè)."
    },
    "Nha Trang": {
        "overview": "Nha Trang là thành phố biển nổi tiếng ở tỉnh Khánh Hòa, được mệnh danh 'Riviera phương Đông'. Nổi tiếng với vịnh biển đẹp, lặn biển, các đảo xung quanh và cuộc sống về đêm sôi động.",
        "best_time": "Tháng 1 đến tháng 8 là tốt nhất. Đẹp nhất tháng 3-6. Tránh tháng 10-12 vì bão và mưa lớn.",
        "cost": "1-2.5 triệu/người/ngày. Khách sạn biển: 500k-2 triệu/đêm. Tour lặn biển 4 đảo: 250-400k/người. Hải sản: 150-500k/bữa.",
        "accommodation": "Đường Trần Phú (gần biển, trung tâm), khu du lịch Bãi Dài. Nổi bật: Vinpearl Nha Trang, Amiana Resort, Sheraton.",
        "food": "Nem nướng Ninh Hòa, bún cá Nha Trang, hải sản tươi, yến sào Khánh Hòa, bánh căn, bún sứa.",
        "checkin": "Vinpearl Land (cáp treo vượt biển dài nhất TG), đảo Hòn Mun (lặn biển), đảo Hòn Tằm, tháp Bà Ponagar, viện Hải dương học, chùa Long Sơn.",
        "tips": "Tháng 6-8 đông khách nhất. Đặt sớm vào mùa hè. Cẩn thận trộm cắp tại bãi biển. Di chuyển: bay từ HCM 1 giờ, tàu hỏa từ HCM 8-9 giờ.",
        "comparison": "So với Đà Nẵng: Nha Trang náo nhiệt hơn về đêm. So với Phú Quốc: Nha Trang dễ tiếp cận hơn, nhiều hoạt động hơn nhưng biển kém trong hơn."
    },
    "Sa Pa": {
        "overview": "Sa Pa là thị xã vùng cao ở tỉnh Lào Cai, nằm ở độ cao 1.600m, nổi tiếng với ruộng bậc thang, núi Fansipan (nóc nhà Đông Dương), và văn hóa các dân tộc thiểu số H'Mông, Dao.",
        "best_time": "Tháng 3-5 (hoa đào, mận nở) và tháng 9-11 (lúa chín vàng) đẹp nhất. Tháng 12-2 có tuyết rơi đẹp nhưng rất lạnh. Tránh tháng 6-8 mưa nhiều.",
        "cost": "1-2 triệu/người/ngày. Cáp treo Fansipan: 700k khứ hồi. Khách sạn: 300k-1.5 triệu/đêm. Tour trekking: 200-500k/người. Thuê xe máy: 120-150k/ngày.",
        "accommodation": "Trung tâm thị trấn Sa Pa, hoặc homestay trong bản làng H'Mông. Nổi bật: Silk Path Grand Resort, Hotel de la Coupole MGallery, các homestay Tả Van, Lao Chải.",
        "food": "Thịt lợn cắp nách, cơm lam, cá hồi Sa Pa, rượu ngô, bánh sắn, trứng vịt lộn nướng, rau cải mèo, thắng cố (lòng ngựa).",
        "checkin": "Đỉnh Fansipan (3.143m), ruộng bậc thang Mù Cang Chải/Tả Phìn, bản Cát Cát, bản Tả Van, thác Bạc, hồ Sa Pa, chợ Sa Pa, nhà thờ đá.",
        "tips": "Mang áo ấm dày, đặc biệt mùa đông. Giày đế bằng khi trekking. Đặt phòng sớm dịp lễ Tết. Di chuyển từ Hà Nội: tàu hỏa 8 tiếng hoặc xe khách 5-6 tiếng.",
        "comparison": "So với Đà Lạt: Sa Pa lạnh hơn, hoang sơ hơn, phù hợp leo núi và trải nghiệm văn hóa dân tộc. So với Mộc Châu: Sa Pa có Fansipan và nổi tiếng hơn quốc tế."
    },
    "Hanoi": {
        "overview": "Hà Nội là thủ đô ngàn năm văn hiến của Việt Nam, trung tâm chính trị, văn hóa lịch sử. Nổi tiếng với 36 phố phường, hồ Hoàn Kiếm, ẩm thực đường phố phong phú và kiến trúc Pháp thuộc.",
        "best_time": "Tháng 10-12 và tháng 3-4 là đẹp nhất (mùa thu và xuân). Tháng 10-11 mát mẻ lý tưởng. Tránh tháng 6-8 nắng nóng và tháng 1-2 lạnh ẩm.",
        "cost": "800k-2 triệu/người/ngày. Khách sạn trung tâm: 300k-1.5 triệu/đêm. Ăn uống ở phố cổ: 50-200k/bữa. Thuê xe máy: 100-150k/ngày.",
        "accommodation": "Phố cổ Hoàn Kiếm (thuận tiện tham quan), khu Tây Hồ (yên tĩnh). Nổi bật: Sofitel Legend Metropole, Hilton Hanoi Opera, các hostel phố cổ.",
        "food": "Phở Hà Nội, bún chả, bún bò nam bộ, chả cá Lã Vọng, bánh cuốn, bánh mì, xôi xéo, cà phê trứng (Giảng), bia hơi Hà Nội.",
        "checkin": "Hồ Hoàn Kiếm, đền Ngọc Sơn, Văn Miếu Quốc Tử Giám, lăng Hồ Chí Minh, hoàng thành Thăng Long, phố đi bộ Hồ Gươm, làng hoa Nhật Tân, Bát Tràng.",
        "tips": "Đi bộ trong phố cổ. Cẩn thận móc túi ở khu đông người. Thử bia hơi vỉa hè. Từ HCM: bay 2 giờ hoặc tàu hỏa 34 giờ.",
        "comparison": "So với TP.HCM: Hà Nội truyền thống, lịch sử hơn. HCM năng động, hiện đại hơn. So với Huế: Hà Nội là thủ đô, nhiều dịch vụ hơn, Huế có di tích cung đình đặc sắc hơn."
    },
    "Ho Chi Minh City": {
        "overview": "TP. Hồ Chí Minh (Sài Gòn) là trung tâm kinh tế lớn nhất Việt Nam, thành phố năng động, sôi động 24/7. Nổi tiếng với hệ thống chợ phong phú, ẩm thực đa dạng và cuộc sống đêm náo nhiệt.",
        "best_time": "Tháng 12 đến tháng 4 (mùa khô) là tốt nhất. Tránh tháng 5-11 mùa mưa (nhưng mưa thường chỉ chiều tối).",
        "cost": "1-3 triệu/người/ngày tùy phong cách. Khách sạn: 300k-3 triệu/đêm. Ăn uống: 50-500k/bữa tùy nhà hàng.",
        "accommodation": "Quận 1 (trung tâm, tiện nghi nhất), Quận 3 (yên tĩnh hơn), Bình Thạnh (gần sân bay Tân Sơn Nhất). Nổi bật: Park Hyatt, Caravelle, các khách sạn boutique quận 1.",
        "food": "Cơm tấm Sài Gòn, bánh mì, hủ tiếu Nam Vang, bún bò Huế, bánh xèo, lẩu dê/bò, hải sản, chè đa dạng. Khu ẩm thực: Bùi Viện, Lê Văn Sỹ, phố ăn đêm.",
        "checkin": "Dinh Độc Lập, Nhà thờ Đức Bà, Bưu điện Trung tâm, chợ Bến Thành, Bảo tàng Chứng tích Chiến tranh, phố đi bộ Nguyễn Huệ, Landmark 81, địa đạo Củ Chi.",
        "tips": "Dùng Grab để di chuyển. Cẩn thận cướp giật ở khu vực đông người. Mặc cả ở chợ. Thời tiết nóng quanh năm, mang đồ mỏng nhẹ.",
        "comparison": "So với Hà Nội: HCM hiện đại, năng động hơn. Hà Nội truyền thống, văn hóa lịch sử hơn. So với Đà Nẵng: HCM đắt hơn, ít biển nhưng nhiều dịch vụ hơn."
    },
    "Da Nang": {
        "overview": "Đà Nẵng là thành phố đáng sống nhất Việt Nam, nằm ở miền Trung. Nổi tiếng với bãi biển Mỹ Khê (top 6 thế giới), cầu Rồng phun lửa, Bà Nà Hills và vị trí gần Hội An, Huế.",
        "best_time": "Tháng 2 đến tháng 8 là tốt nhất. Tháng 5-8 nóng nhất, biển đẹp. Tháng 9-11 mùa mưa bão.",
        "cost": "1-2 triệu/người/ngày. Vé Bà Nà Hills: 750k người lớn. Khách sạn ven biển: 500k-2 triệu/đêm. Hải sản: 150-400k/bữa.",
        "accommodation": "Khu vực bãi biển Mỹ Khê, An Thượng. Nổi bật: Vinpearl Luxury Da Nang, Marriott Da Nang, Fusion Maia Resort.",
        "food": "Mì Quảng, bánh mì Đà Nẵng, bún chả cá, cơm hến, bánh tráng cuốn thịt heo, hải sản Mỹ Khê. Khu ăn uống: đường Trần Phú, Lê Duẩn.",
        "checkin": "Bà Nà Hills, cầu Vàng, bãi biển Mỹ Khê, cầu Rồng (phun lửa tối thứ 7, CN), Ngũ Hành Sơn, Bảo tàng Điêu khắc Chăm, bãi biển Non Nước.",
        "tips": "Xem cầu Rồng phun lửa tối T7-CN. Kết hợp đi Hội An (30 phút), Huế (3 giờ). Đặt vé Bà Nà trước. Di chuyển: bay từ HCM 1 giờ, từ HN 1.5 giờ.",
        "comparison": "So với Nha Trang: Đà Nẵng sạch hơn, hiện đại hơn, nhiều điểm tham quan hơn. So với Hội An: Đà Nẵng năng động hơn, Hội An cổ kính văn hóa hơn."
    }
}

def _extract_destination(text: str) -> str:
    """Extract destination name from text."""
    low = text.lower()
    for pattern, canonical in DESTINATION_KEYWORDS:
        if pattern in low:
            return canonical
    return "Unknown"


def _extract_category(text: str) -> str:
    """Extract category from text."""
    low = text.lower()
    for pattern, canonical in CATEGORY_KEYWORDS:
        if pattern in low:
            return canonical
    return "General"


def _generate_vietnam_kb_records() -> list[dict]:
    """Generate comprehensive Q&A records from Vietnam travel KB."""
    records = []
    
    for dest, info in VIETNAM_TRAVEL_KB.items():
        # Overview
        records.append({
            "Question": f"Tổng quan về {dest} như thế nào?",
            "Answer": info["overview"],
            "Destination": dest,
            "Category": "Overview"
        })
        records.append({
            "Question": f"Tell me about {dest}",
            "Answer": info["overview"],
            "Destination": dest,
            "Category": "Overview"
        })
        
        # Best time
        records.append({
            "Question": f"Thời điểm tốt nhất để đến {dest}?",
            "Answer": info["best_time"],
            "Destination": dest,
            "Category": "Season"
        })
        records.append({
            "Question": f"Đi {dest} mùa nào đẹp nhất?",
            "Answer": info["best_time"],
            "Destination": dest,
            "Category": "Season"
        })
        records.append({
            "Question": f"Best time to visit {dest}?",
            "Answer": info["best_time"],
            "Destination": dest,
            "Category": "Season"
        })
        
        # Cost
        records.append({
            "Question": f"Chi phí đi {dest} hết bao nhiêu?",
            "Answer": info["cost"],
            "Destination": dest,
            "Category": "Budget"
        })
        records.append({
            "Question": f"Du lịch {dest} tốn bao nhiêu tiền?",
            "Answer": info["cost"],
            "Destination": dest,
            "Category": "Budget"
        })
        records.append({
            "Question": f"How much does it cost to visit {dest}?",
            "Answer": info["cost"],
            "Destination": dest,
            "Category": "Budget"
        })
        
        # Accommodation
        records.append({
            "Question": f"Ở đâu khi đến {dest}?",
            "Answer": info["accommodation"],
            "Destination": dest,
            "Category": "Hotel"
        })
        records.append({
            "Question": f"Khách sạn tốt ở {dest}?",
            "Answer": info["accommodation"],
            "Destination": dest,
            "Category": "Hotel"
        })
        records.append({
            "Question": f"Where to stay in {dest}?",
            "Answer": info["accommodation"],
            "Destination": dest,
            "Category": "Hotel"
        })
        
        # Food
        records.append({
            "Question": f"Ăn gì ở {dest}?",
            "Answer": info["food"],
            "Destination": dest,
            "Category": "Food"
        })
        records.append({
            "Question": f"Đặc sản {dest} là gì?",
            "Answer": info["food"],
            "Destination": dest,
            "Category": "Food"
        })
        records.append({
            "Question": f"What to eat in {dest}?",
            "Answer": info["food"],
            "Destination": dest,
            "Category": "Food"
        })
        
        # Check-in spots
        records.append({
            "Question": f"Check-in ở đâu khi đến {dest}?",
            "Answer": info["checkin"],
            "Destination": dest,
            "Category": "Attractions"
        })
        records.append({
            "Question": f"Địa điểm tham quan nổi tiếng ở {dest}?",
            "Answer": info["checkin"],
            "Destination": dest,
            "Category": "Attractions"
        })
        records.append({
            "Question": f"Top attractions in {dest}?",
            "Answer": info["checkin"],
            "Destination": dest,
            "Category": "Attractions"
        })
        
        # Tips
        records.append({
            "Question": f"Những lưu ý khi đi {dest}?",
            "Answer": info["tips"],
            "Destination": dest,
            "Category": "Tips"
        })
        records.append({
            "Question": f"Kinh nghiệm du lịch {dest}?",
            "Answer": info["tips"],
            "Destination": dest,
            "Category": "Tips"
        })
        records.append({
            "Question": f"Travel tips for {dest}?",
            "Answer": info["tips"],
            "Destination": dest,
            "Category": "Tips"
        })
        
        # Comparison
        records.append({
            "Question": f"{dest} so với các điểm đến khác như thế nào?",
            "Answer": info["comparison"],
            "Destination": dest,
            "Category": "Comparison"
        })
        records.append({
            "Question": f"So sánh {dest} với các điểm du lịch khác?",
            "Answer": info["comparison"],
            "Destination": dest,
            "Category": "Comparison"
        })
        
        # Comprehensive query
        records.append({
            "Question": f"Lên kế hoạch du lịch {dest}",
            "Answer": f"**{dest}**\n\n📍 TỔNG QUAN: {info['overview']}\n\n🗓️ THỜI ĐIỂM: {info['best_time']}\n\n💰 CHI PHÍ: {info['cost']}\n\n🏨 LƯU TRÚ: {info['accommodation']}\n\n🍜 ĂN GÌ: {info['food']}\n\n📸 CHECK-IN: {info['checkin']}\n\n💡 LƯU Ý: {info['tips']}",
            "Destination": dest,
            "Category": "Travel Plan"
        })
        
    return records


# ══════════════════════════════════════════════════════
# LOAD CSV FILES
# ══════════════════════════════════════════════════════
def _load_csv_file(filepath: str) -> pd.DataFrame:
    if not os.path.exists(filepath):
        return None
    try:
        for encoding in ['utf-8', 'utf-8-sig', 'latin1', 'iso-8859-1', 'cp1252']:
            try:
                df = pd.read_csv(filepath, encoding=encoding, index_col=None)
                df = df.reset_index(drop=True)
                print(f"[DATA] Loaded {os.path.basename(filepath)}: {len(df):,} records")
                return df
            except Exception:
                continue
        return None
    except Exception as e:
        print(f"[DATA] ⚠️ Error loading {filepath}: {e}")
        return None


def _process_flights_data(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or len(df) == 0:
        return None
    records = []
    for _, row in df.iterrows():
        try:
            source = row.get('source_city', row.get('Source', 'Unknown'))
            dest = row.get('destination_city', row.get('Destination', 'Unknown'))
            if source and dest and source != 'Unknown' and dest != 'Unknown':
                q = f"What flights are available from {source} to {dest}?"
                a = f"There are flights from {source} to {dest} "
                airline = row.get('airline', row.get('Airline', ''))
                duration = row.get('duration', row.get('Duration', ''))
                price = row.get('price', row.get('Price', ''))
                if airline and airline != 'Unknown': a += f"operated by {airline} "
                if duration and duration != 'Unknown': a += f"with a duration of {duration} hours "
                if price and price != 'Unknown': a += f"starting from ${price}"
                records.append({"Question": q, "Answer": a.strip() + ".", "Destination": str(dest), "Category": "Flight"})
        except Exception:
            continue
    return pd.DataFrame(records) if records else None


def _process_hotels_data(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or len(df) == 0:
        return None
    records = []
    for _, row in df.iterrows():
        try:
            name = row.get('name', row.get('Name', ''))
            if not name or name == 'Unknown': continue
            q = f"Tell me about {name} hotel"
            a = f"{name} is a hotel"
            city = row.get('city', row.get('City', 'Unknown'))
            rating = row.get('rating', row.get('Rating', ''))
            price = row.get('price', row.get('Price', ''))
            if city and city != 'Unknown': a += f" located in {city}"
            if rating and rating != 'Unknown': a += f" with a rating of {rating} stars"
            if price and price != 'Unknown': a += f". Rooms start from ${price} per night"
            records.append({"Question": q, "Answer": a.strip() + ".", "Destination": city if (city and city != 'Unknown') else "Unknown", "Category": "Hotel"})
        except Exception:
            continue
    return pd.DataFrame(records) if records else None


def _process_tourism_data(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or len(df) == 0:
        return None
    df = df.reset_index(drop=True)
    col_map = {}
    for c in df.columns:
        cl = c.lower().strip()
        if 'question' in cl and c != 'Question': col_map[c] = 'Question'
        elif 'answer' in cl and c != 'Answer': col_map[c] = 'Answer'
        elif 'destination' in cl or 'place' in cl or 'location' in cl: col_map[c] = 'Destination'
        elif 'category' in cl or 'type' in cl: col_map[c] = 'Category'
    if col_map: df = df.rename(columns=col_map)
    if 'Question' not in df.columns and any(col in df.columns for col in ['description', 'Description']):
        records = []
        desc_col = [col for col in df.columns if 'description' in col.lower()]
        desc_col = desc_col[0] if desc_col else None
        if desc_col:
            for _, row in df.iterrows():
                try:
                    place = row.get('name', row.get('place', 'this destination'))
                    desc = str(row.get(desc_col, ''))
                    if desc and desc != 'nan':
                        records.append({"Question": f"Tell me about {place}", "Answer": desc, "Destination": _extract_destination(desc), "Category": _extract_category(desc)})
                except Exception:
                    continue
        if records: return pd.DataFrame(records)
    return df if 'Question' in df.columns and 'Answer' in df.columns else None


def _combine_datasets() -> pd.DataFrame:
    all_dfs = []
    
    # First, add Vietnam KB
    vn_records = _generate_vietnam_kb_records()
    vn_df = pd.DataFrame(vn_records)
    all_dfs.append(vn_df)
    print(f"[DATA] Vietnam KB: {len(vn_df):,} records")
    
    for key, filepath in DATA_FILES.items():
        df = _load_csv_file(filepath)
        if df is None or len(df) == 0: continue
        if 'flight' in key.lower():
            processed = _process_flights_data(df)
        elif 'hotel' in key.lower():
            processed = _process_hotels_data(df)
        else:
            processed = _process_tourism_data(df)
        if processed is not None and len(processed) > 0:
            processed = processed.reset_index(drop=True)
            all_dfs.append(processed)
    
    if not all_dfs:
        raise FileNotFoundError("Không tìm thấy dữ liệu hợp lệ!")
    
    combined = pd.concat(all_dfs, ignore_index=True)
    combined = combined.reset_index(drop=True)
    print(f"[DATA] Combined {len(all_dfs)} datasets: {len(combined):,} total records")
    return combined


def _normalize(df: pd.DataFrame) -> pd.DataFrame:
    for col in ("Question", "Answer"):
        if col not in df.columns:
            raise ValueError(f"Cột '{col}' thiếu!")
    df = df.reset_index(drop=True)
    df.dropna(subset=["Question", "Answer"], inplace=True)
    df = df.reset_index(drop=True)
    df["Question"] = df["Question"].astype(str).str.strip()
    df["Answer"] = df["Answer"].astype(str).str.strip()
    if "Destination" not in df.columns:
        search = df["Question"] + " " + df["Answer"]
        df["Destination"] = search.apply(_extract_destination)
    if "Category" not in df.columns:
        search = df["Question"] + " " + df["Answer"]
        df["Category"] = search.apply(_extract_category)
    df["Combined"] = (
        df["Destination"].astype(str) + " " +
        df["Category"].astype(str) + " " +
        df["Question"] + " " +
        df["Answer"]
    )
    df = df.reset_index(drop=True)
    print(f"[DATA] Schema: {list(df.columns)}")
    print(f"[DATA] Destinations: {df['Destination'].nunique()} | Categories: {df['Category'].nunique()}")
    return df


def load_dataset() -> pd.DataFrame:
    df = _combine_datasets()
    df = _normalize(df)
    df = df.reset_index(drop=True)
    print(f"[DATA] ✅ Total: {len(df):,} records")
    return df


def build_tfidf(df: pd.DataFrame):
    if "Combined" not in df.columns:
        return
    corpus = df["Combined"].astype(str).str.strip().tolist()
    corpus = [doc for doc in corpus if doc]
    if len(corpus) == 0:
        return
    vectorizer = TfidfVectorizer(max_features=20000, ngram_range=(1, 2), sublinear_tf=True, min_df=1)
    tfidf_matrix = vectorizer.fit_transform(corpus)
    if not hasattr(vectorizer, "idf_"):
        return
    joblib.dump(vectorizer, TFIDF_VECTORIZER_PATH)
    joblib.dump(tfidf_matrix, TFIDF_MATRIX_PATH)
    print(f"[TFIDF] {tfidf_matrix.shape} → artifacts/")


def build_embeddings(df: pd.DataFrame):
    try:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer(EMBEDDING_MODEL)
        embeddings = model.encode(df["Combined"].tolist(), show_progress_bar=True, batch_size=128)
        joblib.dump(embeddings, EMBEDDING_CACHE_PATH)
        print(f"[EMBED] {embeddings.shape} → artifacts/")
    except Exception as e:
        print(f"[EMBED] ⚠️ Error building embeddings: {e}")


def build_label_encoder(df: pd.DataFrame):
    if "Destination" not in df.columns:
        return
    destinations = df["Destination"].astype(str).str.strip().unique().tolist()
    destinations = [d for d in destinations if d and d != 'Unknown']
    if not destinations:
        return
    le = LabelEncoder()
    le.fit(destinations)
    joblib.dump(le, LABEL_ENCODER_PATH)
    print(f"[LABEL] {len(le.classes_)} destinations → artifacts/")


def build_all():
    print("\n[BUILD] Khởi động xây dựng artifacts...")
    df = load_dataset()
    try: build_tfidf(df)
    except Exception as e: print(f"[BUILD] ⚠️ TF-IDF build failed: {e}")
    try: build_embeddings(df)
    except Exception as e: print(f"[BUILD] ⚠️ Embedding build failed: {e}")
    try: build_label_encoder(df)
    except Exception as e: print(f"[BUILD] ⚠️ Label encoder build failed: {e}")
    print("\n✅ Build hoàn thành!")


if __name__ == "__main__":
    build_all()