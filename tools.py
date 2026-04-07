import logging
from langchain_core.tools import tool

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ==================== MOCK DATA ====================
FLIGHTS_DB = {
    ("Hà Nội", "Đà Nẵng"): [
        {"airline": "Vietnam Airlines", "departure": "06:00", "arrival": "07:20", "price": 1_450_000, "class": "economy"},
        {"airline": "Vietnam Airlines", "departure": "14:00", "arrival": "15:20", "price": 2_800_000, "class": "business"},
        {"airline": "VietJet Air", "departure": "08:30", "arrival": "09:50", "price": 890_000, "class": "economy"},
        {"airline": "Bamboo Airways", "departure": "11:00", "arrival": "12:20", "price": 1_200_000, "class": "economy"}
    ],
    ("Hà Nội", "Phú Quốc"): [
        {"airline": "Vietnam Airlines", "departure": "07:00", "arrival": "09:15", "price": 2_100_000, "class": "economy"},
        {"airline": "VietJet Air", "departure": "10:00", "arrival": "12:15", "price": 1_350_000, "class": "economy"},
        {"airline": "VietJet Air", "departure": "16:00", "arrival": "18:15", "price": 1_100_000, "class": "economy"}
    ],
    ("Hà Nội", "Hồ Chí Minh"): [
        {"airline": "Vietnam Airlines", "departure": "06:00", "arrival": "08:10", "price": 1_600_000, "class": "economy"},
        {"airline": "VietJet Air", "departure": "07:30", "arrival": "09:40", "price": 950_000, "class": "economy"},
        {"airline": "Bamboo Airways", "departure": "12:00", "arrival": "14:10", "price": 1_300_000, "class": "economy"},
        {"airline": "Vietnam Airlines", "departure": "18:00", "arrival": "20:10", "price": 3_200_000, "class": "business"}
    ],
    ("Hồ Chí Minh", "Đà Nẵng"): [
        {"airline": "Vietnam Airlines", "departure": "09:00", "arrival": "10:20", "price": 1_300_000, "class": "economy"},
        {"airline": "VietJet Air", "departure": "13:00", "arrival": "14:20", "price": 780_000, "class": "economy"}
    ],
    ("Hồ Chí Minh", "Phú Quốc"): [
        {"airline": "Vietnam Airlines", "departure": "08:00", "arrival": "09:00", "price": 1_100_000, "class": "economy"},
        {"airline": "VietJet Air", "departure": "15:00", "arrival": "16:00", "price": 650_000, "class": "economy"}
    ]
}

HOTELS_DB = {
    "Đà Nẵng": [
        {"name": "Pullman Resort", "price_per_night": 1_800_000, "area": "Mỹ Khê", "rating": 4.5, "stars": 5},
        {"name": "Sala Danang", "price_per_night": 1_200_000, "area": "Mỹ Khê", "rating": 4.3, "stars": 4},
        {"name": "Hai Duong Hotel", "price_per_night": 650_000, "area": "Sơn Trà", "rating": 4.1, "stars": 3},
        {"name": "Danang Central Hostel", "price_per_night": 250_000, "area": "Hải Châu", "rating": 4.6, "stars": 2},
        {"name": "My Khe Beach Bungalow", "price_per_night": 350_000, "area": "An Thượng", "rating": 4.7, "stars": 3}
    ],
    "Phú Quốc": [
        {"name": "JW Marriott", "price_per_night": 3_500_000, "area": "Bãi Dài", "rating": 4.4, "stars": 5},
        {"name": "Vinpearl Resort", "price_per_night": 1_500_000, "area": "Bãi Trường", "rating": 4.2, "stars": 5},
        {"name": "Phu Quoc Eco Hotel", "price_per_night": 800_000, "area": "Dương Đông", "rating": 4.0, "stars": 3},
        {"name": "Chez Carole Beach Resort", "price_per_night": 200_000, "area": "Dương Đông", "rating": 4.5, "stars": 4}
    ],
    "Hồ Chí Minh": [
        {"name": "Rex Hotel", "price_per_night": 2_800_000, "area": "Quận 1", "rating": 4.3, "stars": 5},
        {"name": "Liberty Central", "price_per_night": 1_400_000, "area": "Quận 1", "rating": 4.1, "stars": 4},
        {"name": "Cochin Zen Hotel", "price_per_night": 550_000, "area": "Quận 1", "rating": 4.4, "stars": 3},
        {"name": "Saigon Backpackers Hostel", "price_per_night": 180_000, "area": "Quận 1", "rating": 4.6, "stars": 2}
    ]
}

# ==================== TOOLS ====================
@tool
def search_flights(origin: str, destination: str) -> str:
    """Tìm chuyến bay giữa hai thành phố, có thử chiều ngược lại."""
    try:
        key = (origin, destination)
        if key in FLIGHTS_DB:
            flights = FLIGHTS_DB[key]
            direction = f"{origin} → {destination}"
        else:
            rev_key = (destination, origin)
            if rev_key in FLIGHTS_DB:
                flights = FLIGHTS_DB[rev_key]
                direction = f"{destination} → {origin} (chiều ngược)"
            else:
                return f"❌ Không tìm thấy chuyến bay từ {origin} đến {destination}."
        lines = [f"✈️ Các chuyến bay {direction}:"]
        for i, f in enumerate(flights, 1):
            price_str = f"{f['price']:,}".replace(",", ".")
            lines.append(f"{i}. {f['airline']} - {f['departure']} → {f['arrival']} - {price_str}đ ({f['class']})")
        return "\n".join(lines)
    except Exception as e:
        logger.error(f"Lỗi trong search_flights: {e}")
        return f"❌ Lỗi hệ thống khi tra cứu chuyến bay: {e}"

@tool
def search_hotels(city: str, max_price_per_night: int = 99999999) -> str:
    """Tìm khách sạn theo thành phố, lọc theo giá, sắp xếp theo rating giảm dần, hiển thị số sao."""
    try:
        if city not in HOTELS_DB:
            return f"❌ Không có dữ liệu khách sạn cho {city}."
        hotels = HOTELS_DB[city]
        filtered = [h for h in hotels if h["price_per_night"] <= max_price_per_night]
        if not filtered:
            price_str = f"{max_price_per_night:,}".replace(",", ".")
            return f"🏨 Không tìm thấy khách sạn tại {city} với giá dưới {price_str}đ/đêm. Hãy thử tăng ngân sách."
        filtered.sort(key=lambda x: x["rating"], reverse=True)
        price_str_limit = f"{max_price_per_night:,}".replace(",", ".")
        lines = [f"🏨 Khách sạn tại {city} (giá ≤ {price_str_limit}đ/đêm):"]
        for i, h in enumerate(filtered, 1):
            price_str = f"{h['price_per_night']:,}".replace(",", ".")
            lines.append(f"{i}. {h['name']} - {price_str}đ/đêm - {h['stars']}★ - Khu vực: {h['area']} - ⭐ {h['rating']}/5")
        return "\n".join(lines)
    except Exception as e:
        logger.error(f"Lỗi trong search_hotels: {e}")
        return f"❌ Lỗi hệ thống khi tra cứu khách sạn: {e}"

@tool
def calculate_budget(total_budget: int, expenses: str) -> str:
    """
    Tính ngân sách còn lại.
    expenses định dạng: 'tên1:số1,tên2:số2' (VD: 'vé_máy_bay:1100000,khách_sạn:650000')
    """
    try:
        items = expenses.split(",")
        expense_dict = {}
        for item in items:
            if ":" not in item:
                raise ValueError(f"Định dạng sai: '{item}' thiếu dấu hai chấm")
            name, amount_str = item.split(":", 1)
            amount = int(amount_str.strip())
            expense_dict[name.strip()] = amount
    except Exception as e:
        logger.error(f"Lỗi parse chi phí: {e}")
        return f"❌ Lỗi parse chi phí: {e}. Vui lòng dùng đúng định dạng 'tên:số,ten2:số2'"

    total_expense = sum(expense_dict.values())
    remaining = total_budget - total_expense

    lines = ["📊 Bảng chi phí:"]
    for name, amt in expense_dict.items():
        lines.append(f"  - {name}: {amt:,}đ".replace(",", "."))
    lines.append("---")
    lines.append(f"💰 Tổng chi: {total_expense:,}đ".replace(",", "."))
    lines.append(f"💵 Ngân sách: {total_budget:,}đ".replace(",", "."))
    if remaining >= 0:
        lines.append(f"✅ Còn lại: {remaining:,}đ".replace(",", "."))
    else:
        shortage = -remaining
        lines.append(f"⚠️ Vượt ngân sách {shortage:,}đ! Cần điều chỉnh.".replace(",", "."))
    return "\n".join(lines)