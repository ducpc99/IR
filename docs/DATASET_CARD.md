# Route Viettel · Dữ liệu P1 · RC1

**Chỉ dùng thử quy trình có giám sát.** Đơn vị là một câu hỏi có tham chiếu. Chưa có nhãn năng lực của LLM. Bản này không đại diện cho phân bố yêu cầu thực tế của Viettel.

| Lĩnh vực gốc | Ban đầu | Ứng viên | Chờ |
|---|---:|---:|---:|
| Toán | 6.000 | 2.820 | 3.180 |
| Vật lý | 6.000 | 5.670 | 330 |
| Sinh học | 6.000 | 5.761 | 239 |
| Y học | 6.000 | 4.489 | 1.511 |
| Hóa học/STEM | 6.000 | 5.879 | 121 |
| Tổng | 30.000 | 24.619 | 5.381 |

Ứng viên gồm 19.694 câu huấn luyện, 2.453 xác thực, 2.472 kiểm thử. Bảo lưu tập gốc từng ID. Có 10 mã nguồn còn trong ứng viên. 21.265 câu trắc nghiệm chiếm 86,38%, tăng từ 73,33%. Các lĩnh vực ban đầu có số câu bằng nhau. Sau sàng lọc, Toán chỉ còn 11,45%. Cần công bố cả số lượng và kết quả riêng theo dạng câu. So sánh chung có thể bị chi phối bởi khả năng xử lý trắc nghiệm.

Xem [thông tin gốc](../data/balanced/distribution.json), [nguồn và kiểu câu](../reports/ducpc/R3.md) và [đầu ra](../reports/ducpc/R5.json). Có 11.535 bản ghi gốc thiếu phiên bản kho ban đầu. Truy được tệp trung gian bất biến và ID, chưa thể tái thu thập chính xác mọi nguồn từ đầu. Việc biết nhà cung cấp không chứng minh quyền phân phối hoặc sử dụng thương mại. Kiểm tra giấy phép từng nguồn trước khi chuyển giao nội dung. Chỉ phát hành mã, thống kê và chỉ mục bổ sung.

## Điều kiện mở rộng

1. Kiểm tra thủ công câu hỏi, ngữ cảnh, đáp án và độ chính xác chấm theo từng dạng. Tách chuyên gia và mẫu rủi ro khỏi mẫu ước lượng.
2. Phân xử các cặp bị đánh dấu và bổ sung kiểm tra diễn đạt lại. Xác nhận bản RouterArena và các tệp đối chứng nội bộ với nhóm.
3. Chốt mô hình, cấu hình, ngân sách và kiểm tra chạy thử. Xem chi phí, tỷ lệ hết thời gian, phản hồi không đọc được và khác biệt năng lực trên cùng tập hợp lệ.
4. Tạm dừng từng nhóm có lỗi hệ thống, khắc phục và kiểm tra lại trước khi chạy lớn. Không dùng mô phỏng làm nhãn P1.
