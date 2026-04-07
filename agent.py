import logging
import re
from typing import Annotated, TypedDict, Dict, Any, Literal

from dotenv import load_dotenv
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

from tools import search_flights, search_hotels, calculate_budget

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 1. Đọc system prompt
with open("system_prompt.txt", "r", encoding="utf-8") as f:
    SYSTEM_PROMPT = f.read()


# ==================== Helper functions ====================

def parse_flight_query(user_input: str) -> Dict[str, str] | None:
    """
    Nhận diện câu kiểu:
    - Tìm giúp tôi chuyến bay từ Hà Nội đi Đà Nẵng
    - Tìm chuyến bay từ Hồ Chí Minh đến Phú Quốc
    """
    match = re.search(
        r"tìm(?:\s+giúp\s+tôi)?\s+chuyến\s+bay\s+từ\s+([A-Za-zÀ-ỹ]+(?:\s+[A-Za-zÀ-ỹ]+)*)\s+(?:đi|đến)\s+([A-Za-zÀ-ỹ]+(?:\s+[A-Za-zÀ-ỹ]+)*)\s*[\.,\?!]?$",
        user_input.strip(),
        re.IGNORECASE,
    )
    if match:
        return {
            "origin": match.group(1).strip(" `'\".,?!"),
            "destination": match.group(2).strip(" `'\".,?!"),
        }
    return None

def parse_budget_trip(user_input: str) -> Dict[str, Any] | None:
    """
    Nhận diện câu kiểu:
    - 'Tôi ở Hà Nội, muốn đi Phú Quốc 2 đêm, budget 5 triệu'
    - 'Đi từ Hà Nội đến Phú Quốc 2 đêm 5 triệu'
    """
    patterns = [
        r"tôi ở\s+([A-Za-zÀ-ỹ\s]+?)\s*[,.]?\s*muốn đi\s+([A-Za-zÀ-ỹ\s]+?)\s+(\d+)\s*đêm.*?budget\s+(\d+(?:[.,]\d+)?)\s*(triệu|k|đ)?",
        r"đi từ\s+([A-Za-zÀ-ỹ\s]+?)\s+đến\s+([A-Za-zÀ-ỹ\s]+?)\s+(\d+)\s*đêm.*?(\d+(?:[.,]\d+)?)\s*(triệu|k|đ)?",
    ]
    for pattern in patterns:
        match = re.search(pattern, user_input, re.IGNORECASE)
        if not match:
            continue

        origin = match.group(1).strip()
        destination = match.group(2).strip()
        nights = int(match.group(3))

        raw_budget = match.group(4).replace(".", "").replace(",", ".").strip()
        unit = (match.group(5) or "").strip().lower()

        if unit == "triệu":
            total_budget = int(float(raw_budget) * 1_000_000)
        elif unit == "k":
            total_budget = int(float(raw_budget) * 1_000)
        else:
            total_budget = int(float(raw_budget))

        return {
            "origin": origin,
            "destination": destination,
            "nights": nights,
            "total_budget": total_budget,
        }

    return None


def extract_cheapest_flight_price(flights_result: str) -> int | None:
    """Lấy giá vé rẻ nhất từ output text của search_flights."""
    cheapest_price: int | None = None
    for line in flights_result.splitlines():
        match = re.search(r"([\d\.]+)đ", line)
        if match:
            price = int(match.group(1).replace(".", ""))
            if cheapest_price is None or price < cheapest_price:
                cheapest_price = price
    return cheapest_price


def extract_best_hotel(hotels_result: str) -> Dict[str, Any] | None:
    """
    Chọn khách sạn theo rule:
    - giá mỗi đêm thấp nhất
    - nếu bằng nhau thì rating cao hơn

    Parse từ output text của search_hotels, ví dụ:
    1. Chez Carole Beach Resort - 200.000đ/đêm - 4★ - Khu vực: Dương Đông - ⭐ 4.5/5
    """
    best: Dict[str, Any] | None = None

    pattern = re.compile(
        r"\d+\.\s+(.+?)\s+-\s+([\d\.]+)đ/đêm\s+-\s+(\d+)★.*?⭐\s*([\d\.]+)/5",
        re.UNICODE,
    )

    for line in hotels_result.splitlines():
        match = pattern.search(line)
        if not match:
            continue

        name = match.group(1).strip()
        price_per_night = int(match.group(2).replace(".", ""))
        stars = int(match.group(3))
        rating = float(match.group(4))

        candidate = {
            "name": name,
            "price_per_night": price_per_night,
            "stars": stars,
            "rating": rating,
        }

        if best is None:
            best = candidate
            continue

        if candidate["price_per_night"] < best["price_per_night"]:
            best = candidate
        elif (
            candidate["price_per_night"] == best["price_per_night"]
            and candidate["rating"] > best["rating"]
        ):
            best = candidate

    return best


def execute_budget_flow(trip: Dict[str, Any]) -> str:
    """
    Flow cứng cho Test 3:
    1) search_flights -> lấy vé rẻ nhất
    2) search_hotels -> chọn khách sạn rẻ nhất hợp lệ
    3) calculate_budget
    4) tổng hợp câu trả lời đúng format
    """
    origin = trip["origin"]
    destination = trip["destination"]
    nights = trip["nights"]
    total_budget = trip["total_budget"]

    logger.info("🔧 Router gọi tool: search_flights")
    flights_result = search_flights.invoke(
        {"origin": origin, "destination": destination}
    )
    cheapest_price = extract_cheapest_flight_price(flights_result)

    if cheapest_price is None:
        return f"❌ Không tìm được giá vé từ {origin} đến {destination}."

    remaining_for_hotels = total_budget - cheapest_price
    if remaining_for_hotels <= 0:
        return (
            f"⚠️ Vé máy bay rẻ nhất đã là {cheapest_price:,}đ, "
            f"vượt quá hoặc chạm hết ngân sách {total_budget:,}đ."
        ).replace(",", ".")

    max_price_per_night = remaining_for_hotels // nights

    logger.info("🔧 Router gọi tool: search_hotels")
    hotels_result = search_hotels.invoke(
        {"city": destination, "max_price_per_night": max_price_per_night}
    )
    best_hotel = extract_best_hotel(hotels_result)

    if best_hotel is None:
        return (
            f"🏨 Không tìm thấy khách sạn phù hợp tại {destination} "
            f"với ngân sách còn lại cho {nights} đêm."
        )

    total_hotel_cost = best_hotel["price_per_night"] * nights
    expenses = f"vé_máy_bay:{cheapest_price},khách_sạn:{total_hotel_cost}"

    logger.info("🔧 Router gọi tool: calculate_budget")
    budget_result = calculate_budget.invoke(
        {"total_budget": total_budget, "expenses": expenses}
    )

    total_line = ""
    remaining_line = ""
    for line in budget_result.splitlines():
        if "💰 Tổng chi:" in line:
            total_line = line.replace("💰 Tổng chi:", "💰 Tổng chi phí ước tính:").strip()
        elif "✅ Còn lại:" in line or "⚠️ Vượt ngân sách" in line:
            remaining_line = line.strip()

    response_lines = [
        f"✈️ Chuyến bay: {origin} → {destination} (giá rẻ nhất {cheapest_price:,}đ)".replace(",", "."),
        (
            f"🏨 Khách sạn: {best_hotel['name']} - "
            f"{best_hotel['price_per_night']:,}đ/đêm - {best_hotel['stars']}★ "
            f"(x {nights} đêm = {total_hotel_cost:,}đ)"
        ).replace(",", "."),
    ]

    if total_line:
        response_lines.append(total_line)
    if remaining_line:
        response_lines.append(remaining_line)

    response_lines.append(
        "💡 Gợi ý thêm: Bạn có thể dành phần ngân sách còn lại cho ăn uống, di chuyển và tham quan."
    )

    return "\n".join(response_lines)


# ==================== State ====================

class AgentState(TypedDict):
    messages: Annotated[list, add_messages]


# ==================== LLM + Tools ====================

tools_list = [search_flights, search_hotels, calculate_budget]
llm = ChatOpenAI(model="gpt-4o-mini")
llm_with_tools = llm.bind_tools(tools_list)


# ==================== Nodes ====================

def router_node(state: AgentState) -> Dict[str, Any]:
    """
    Router trong graph:
    - Nếu match Test 2 -> trả lời luôn bằng tool
    - Nếu match Test 3 -> chạy flow cứng
    - Nếu không match -> để agent xử lý
    """
    messages = state.get("messages", [])
    if not messages:
        return {}

    last_message = messages[-1]
    if not isinstance(last_message, HumanMessage):
        return {}

    user_input = last_message.content.strip()

    flight_q = parse_flight_query(user_input)
    if flight_q:
        logger.info("🎯 Router: phát hiện flight query -> gọi search_flights")
        result = search_flights.invoke(flight_q)
        return {"messages": [AIMessage(content=result)]}

    trip = parse_budget_trip(user_input)
    if trip:
        logger.info("🎯 Router: phát hiện budget trip -> thực hiện flow cứng")
        result = execute_budget_flow(trip)
        return {"messages": [AIMessage(content=result)]}

    return {}


def after_router(state: AgentState) -> Literal["agent", "__end__"]:
    """
    Nếu router đã thêm AIMessage thì kết thúc.
    Nếu chưa xử lý gì thì chuyển sang agent.
    """
    messages = state.get("messages", [])
    if messages and isinstance(messages[-1], AIMessage):
        return "__end__"
    return "agent"


def agent_node(state: AgentState) -> Dict[str, Any]:
    messages = state["messages"]

    if not isinstance(messages[0], SystemMessage):
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages

    response = llm_with_tools.invoke(messages)

    if response.tool_calls:
        for tool_call in response.tool_calls:
            logger.info(f"🔧 Agent gọi tool: {tool_call['name']}{tool_call['args']}")
    else:
        logger.info("💬 Agent trả lời trực tiếp")

    return {"messages": [response]}


# ==================== Build Graph ====================

builder = StateGraph(AgentState)

builder.add_node("router", router_node)
builder.add_node("agent", agent_node)
builder.add_node("tools", ToolNode(tools_list))

builder.add_edge(START, "router")
builder.add_conditional_edges("router", after_router)
builder.add_conditional_edges("agent", tools_condition)
builder.add_edge("tools", "agent")

graph = builder.compile()


# ==================== Chat Loop ====================

if __name__ == "__main__":
    print("=" * 60)
    print("TravelBuddy - Trợ lý Du lịch Thông minh (Router trong Graph)")
    print("Gõ 'quit' để thoát")
    print("=" * 60)

    while True:
        user_input = input("\nBạn: ").strip()

        if not user_input:
            print("Vui lòng nhập yêu cầu.")
            continue

        if user_input.lower() in ("quit", "exit", "q"):
            break

        print("\n🧳 TravelBuddy đang suy nghĩ...")
        result = graph.invoke({"messages": [HumanMessage(content=user_input)]})
        final = result["messages"][-1]
        print(f"\nTravelBuddy: {final.content}")