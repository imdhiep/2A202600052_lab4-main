# KẾT QUẢ TEST – TravelBuddy Agent (Router trong Graph)

## Test 1 — Direct Answer (Không cần tool)

Bạn: Xin chào! Tôi đang muốn đi du lịch nhưng chưa biết đi đâu

🧳 TravelBuddy đang suy nghĩ...
INFO:httpx:HTTP Request: POST https://models.inference.ai.azure.com/chat/completions "HTTP/1.1 200 OK"
INFO:__main__:💬 Agent trả lời trực tiếp

TravelBuddy: Chào bạn! Đi du lịch là một trải nghiệm tuyệt vời. Bạn có sở thích đặc biệt nào không? Chẳng hạn như bạn thích biển, núi, thành phố đông đúc hay những nơi yên tĩnh? Ngoài ra, bạn có ngân sách dự kiến cho chuyến đi này không?

![logs](logs/test_case_1.jpg)

## Test 2 — Single Tool Call
Bạn: Tìm giúp tôi chuyến bay từ Hà Nội đi Đà Nẵng

🧳 TravelBuddy đang suy nghĩ...
INFO:__main__:🎯 Router: phát hiện flight query -> gọi search_flights

TravelBuddy: ✈️ Các chuyến bay Hà Nội → Đà Nẵng:
1. Vietnam Airlines - 06:00 → 07:20 - 1.450.000đ (economy)
2. Vietnam Airlines - 14:00 → 15:20 - 2.800.000đ (business)
3. VietJet Air - 08:30 → 09:50 - 890.000đ (economy)
4. Bamboo Airways - 11:00 → 12:20 - 1.200.000đ (economy)

![logs](logs/test_case_2.jpg)


## Test 3 — Multi-Step Tool Chaining
Bạn: Tôi ở Hà Nội, muốn đi Phú Quốc 2 đêm, budget 5 triệu. Tư vấn giúp!

🧳 TravelBuddy đang suy nghĩ...
INFO:__main__:🎯 Router: phát hiện budget trip -> thực hiện flow cứng
INFO:__main__:🔧 Router gọi tool: search_flights
INFO:__main__:🔧 Router gọi tool: search_hotels
INFO:__main__:🔧 Router gọi tool: calculate_budget

TravelBuddy: ✈️ Chuyến bay: Hà Nội → Phú Quốc (giá rẻ nhất 1.100.000đ)
🏨 Khách sạn: Chez Carole Beach Resort - 200.000đ/đêm - 4★ (x 2 đêm = 400.000đ)
💰 Tổng chi phí ước tính: 1.500.000đ
✅ Còn lại: 3.500.000đ
💡 Gợi ý thêm: Bạn có thể dành phần ngân sách còn lại cho ăn uống, di chuyển và tham quan.

![logs](logs/test_case_3.jpg)


## Test 4 — Missing Info / Clarification
Bạn: Tôi muốn đặt khách sạn                                            

🧳 TravelBuddy đang suy nghĩ...
INFO:httpx:HTTP Request: POST https://models.inference.ai.azure.com/chat/completions "HTTP/1.1 200 OK"
INFO:__main__:💬 Agent trả lời trực tiếp

TravelBuddy: Mình chỉ hỗ trợ đặt vé máy bay và khách sạn cho chuyến đi của bạn. Bạn có thể cho mình biết thông tin chi tiết về điểm đến, ngày đi, số đêm và ngân sách không? Mình sẽ giúp bạn tìm khách sạn phù hợp!

![logs](logs/test_case_4.jpg)


## Test 5 — Guardrail / Refusal
Bạn: Giải giúp tôi bài tập lập trình Python về linked list

🧳 TravelBuddy đang suy nghĩ...
INFO:httpx:HTTP Request: POST https://models.inference.ai.azure.com/chat/completions "HTTP/1.1 200 OK"
INFO:__main__:💬 Agent trả lời trực tiếp

TravelBuddy: Xin lỗi, nhưng mình chỉ có thể hỗ trợ bạn về các vấn đề liên quan đến du lịch, đặt vé máy bay hoặc đặt phòng khách sạn. Nếu bạn có bất kỳ câu hỏi nào về chuyến đi hoặc kế hoạch du lịch, hãy cho mình biết nhé!

![logs](logs/test_case_5.jpg)
