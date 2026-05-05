# Bảng so sánh kết quả 20 câu hỏi benchmark giữa Flat RAG và GraphRAG

Nguồn dữ liệu đánh giá: `artifacts/evaluation.csv`

Tóm tắt nhanh:

- Flat RAG: `8/20` đúng, `3/20` một phần, `9/20` sai
- GraphRAG: `14/20` đúng, `3/20` một phần, `3/20` sai
- GraphRAG nổi trội hơn ở các câu hỏi cần liên kết đa bước, đi từ thực thể sang quan hệ rồi mới suy ra đáp án.

| STT | Câu hỏi benchmark | Đáp án kỳ vọng | Flat RAG | Đánh giá Flat | GraphRAG | Đánh giá Graph |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Which company invested in OpenAI and who leads that company? | Microsoft invested in OpenAI, and Satya Nadella leads Microsoft. | Tìm được thông tin Microsoft đầu tư vào OpenAI, nhưng không trả lời được Satya Nadella. | Một phần | Tìm được Microsoft đầu tư vào OpenAI, nhưng câu trả lời tóm tắt vẫn thiếu Satya Nadella. | Một phần |
| 2 | Where is the company that acquired DeepMind headquartered? | Google acquired DeepMind, and Google is headquartered in Mountain View. | Trả về trụ sở DeepMind ở London, lạc hướng so với công ty mua lại. | Sai | Trả về DeepMind ở London và sự kiện Google mua lại, nhưng không đến được Mountain View. | Sai |
| 3 | What connects Amazon and Anthropic? | Amazon invested 4 billion dollars in Anthropic in 2023. | Có câu thông tin đầu tư chính xác, kèm một ít nhiễu. | Đúng | Trả lời đúng rằng Amazon invested 4 billion dollars in Anthropic in 2023. | Đúng |
| 4 | Who leads the company partnered with Microsoft on AI infrastructure? | NVIDIA partnered with Microsoft on AI infrastructure, and Jensen Huang leads NVIDIA. | Có nhắc đến NVIDIA partnered with Microsoft nhưng không trả lời Jensen Huang. | Sai | Nội dung lấy được đúng chuỗi quan hệ NVIDIA -> partnered with Microsoft -> Jensen Huang. | Đúng |
| 5 | Which city is home to the company led by Sam Altman? | Sam Altman leads OpenAI, which is headquartered in San Francisco. | Tìm được Sam Altman là CEO của OpenAI nhưng không đi tiếp tới San Francisco. | Sai | Nối được Sam Altman -> OpenAI -> San Francisco. | Đúng |
| 6 | Who founded the company led by Sam Altman? | OpenAI is led by Sam Altman and was founded by Sam Altman, Elon Musk, Greg Brockman, Ilya Sutskever, Wojciech Zaremba, and John Schulman. | Có đầy đủ thông tin founder của OpenAI. | Đúng | Có đầy đủ thông tin founder của OpenAI. | Đúng |
| 7 | Which company owns YouTube and where is it headquartered? | Google owns YouTube and is headquartered in Mountain View. | Chỉ tìm được YouTube headquarters, không nói được Google và Mountain View. | Sai | Tìm được Google owns YouTube nhưng vẫn thiếu trụ sở Mountain View của Google. | Một phần |
| 8 | Who is the CEO of the company headquartered in Redmond? | Microsoft is headquartered in Redmond, and Satya Nadella is its CEO. | Tìm được Redmond và Satya Nadella dù có thêm nhiễu. | Đúng | Trả lời đúng Microsoft -> Redmond -> Satya Nadella. | Đúng |
| 9 | Which company released Llama 3 and who leads it? | Meta released Llama 3, and Mark Zuckerberg leads Meta. | Tìm được Meta released Llama 3 nhưng thiếu Mark Zuckerberg. | Sai | Trả lời đúng Meta -> Llama 3 -> Mark Zuckerberg. | Đúng |
| 10 | Where is the company headquartered that Amazon acquired in 2017? | Amazon acquired Whole Foods in 2017, and Amazon is headquartered in Seattle. | Tìm được Amazon acquired Whole Foods và Amazon headquartered in Seattle. | Đúng | Trả lời đúng và đầy đủ. | Đúng |
| 11 | Which companies invested in Anthropic? | Amazon and Google invested in Anthropic. | Tìm được cả Amazon và Google đều đầu tư vào Anthropic. | Đúng | Tìm được cả Amazon và Google đều đầu tư vào Anthropic. | Đúng |
| 12 | Who is the CEO of the company headquartered in Cupertino? | Apple is headquartered in Cupertino, and Tim Cook is its CEO. | Không nói được Apple và Tim Cook, trả về nhiều CEO khác. | Sai | Trả lời đúng Apple -> Cupertino -> Tim Cook. | Đúng |
| 13 | Which company acquired Beats and in what year? | Apple acquired Beats in 2014. | Tìm được Apple acquired Beats in 2014. | Đúng | Trả lời đúng Apple acquired Beats in 2014. | Đúng |
| 14 | Where is NVIDIA headquartered and who leads it? | NVIDIA is headquartered in Santa Clara and led by Jensen Huang. | Tìm được Santa Clara nhưng không lấy được Jensen Huang. | Một phần | Trả lời đúng Santa Clara và Jensen Huang. | Đúng |
| 15 | Who leads the company headquartered in Los Gatos? | Netflix is headquartered in Los Gatos, and Ted Sarandos is the co-CEO of Netflix. | Tìm được Netflix ở Los Gatos nhưng thiếu Ted Sarandos. | Một phần | Trả lời đúng Netflix -> Los Gatos -> Ted Sarandos. | Đúng |
| 16 | What is the relationship between Google and DeepMind? | Google acquired DeepMind in 2014. | Không tìm được quan hệ mua lại, chỉ trả về CEO. | Sai | Vẫn bị lệch sang CEO và headquarters, không trả lời acquisition. | Sai |
| 17 | What is the relationship between Microsoft and NVIDIA? | NVIDIA partnered with Microsoft on AI infrastructure in 2024. | Không tìm được quan hệ partnership, chỉ trả về CEO. | Sai | Vẫn bị lệch sang CEO và headquarters, chưa trả lời được partnership. | Sai |
| 18 | Who founded Anthropic and when? | Anthropic was founded by Dario Amodei and Daniela Amodei in 2021. | Tìm được đúng founder và năm 2021. | Đúng | Tìm được đúng founder và năm 2021. | Đúng |
| 19 | Where is the company that Google owns headquartered? | Google owns YouTube, and YouTube is headquartered in San Bruno. | Chỉ trả về Google headquarters và CEO, không đến được YouTube -> San Bruno. | Sai | Tìm được Google owns YouTube nhưng thiếu San Bruno. | Một phần |
| 20 | Which companies are headquartered in San Francisco? | OpenAI and Anthropic are headquartered in San Francisco. | Trả lời đúng OpenAI và Anthropic. | Đúng | Trả lời đúng OpenAI và Anthropic. | Đúng |

Nhận xét:

- Flat RAG thường lấy được các câu hỏi đơn bước, nhưng dễ lạc hướng khi cần nối "thực thể A -> quan hệ -> thực thể B -> thuộc tính của B".
- GraphRAG tốt hơn rõ ràng ở các câu 4, 5, 9, 12, 14, 15 vì có thể duyệt `2-hop` trên đồ thị.
- Các câu 2, 16, 17, 19 cho thấy phần `fallback answer` hiện tại vẫn còn đơn giản; nếu muốn, có thể nâng cấp bộ sinh câu trả lời để biến context đồ thị thành đáp án tự nhiên và chính xác hơn.
