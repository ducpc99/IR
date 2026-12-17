# Bàn giao P1 · RC1 · 17/12/2026

**Cho phép thử quy trình có giám sát trên 150 câu huấn luyện. Chưa đủ căn cứ chạy hàng loạt.** Không có điểm chất lượng, chi phí hay độ trễ từ mô hình thật.

| Vòng | Trạng thái | Bằng chứng và việc tiếp theo |
|---|---|---|
| [R2](R2.md) | PARTIAL | 0 trùng chuẩn hóa, 10.887 cặp xuyên tập và 12 cặp với RouterArena cần xem, 1.662 ID nội bộ tạm giữ. Cần phân xử ngữ nghĩa. |
| [R3](R3.md) | PARTIAL | 1.712 ID có cờ. Xác minh phiên bản nguồn và chuyên môn. |
| [R4](R4.md) | PARTIAL | So ba phương án, kiểm kê ngoài 161 mẫu. Chưa có mẫu bổ sung đạt chuẩn. |
| [R5](R5.md) | PARTIAL | 25.374 tham chiếu đọc được. 24.619 còn lại sau đối chiếu các cờ. Cần kiểm định chấm thực tế. |
| [R6](R6.md) | PASS mô phỏng | 150 câu, 100 thăm dò riêng, 300 lượt giả lập. Chờ cấu hình thực thi. |
| [R7](R7.md) | PARTIAL | 60 kiểm thử đạt, bản dựng tái lập. 400 dòng chờ người đánh giá. |
| R8 | PARTIAL | Phát hành bộ công cụ RC1. Chưa phê duyệt bộ dữ liệu chính thức. |

**Đối soát** · 30.000 = 24.619 giữ nguyên nội dung + 5.381 chờ. Không sửa, thêm, xóa hay thay thế bản ghi gốc. Tỷ lệ có đáp án đọc được là 84,58%, tỷ lệ có thể thử chấm sau sàng lọc là 82,06%. Không có ước lượng lỗi từ người đánh giá.

**Bàn giao** · [Danh sách chạy thử](pilot.json) · [Phiếu hậu kiểm](human_review.csv) · [Báo cáo sau](audit_after.json) · [Mã kiểm tra](checksums.json) · [Thay đổi theo vòng](../../docs/CHANGELOG.md)

**Thực hiện** · [Tái lập](../../docs/REPRODUCIBILITY.md) · [Phương pháp](../../docs/DATA_METHODOLOGY.md) · [Phạm vi dữ liệu](../../docs/DATASET_CARD.md) · [Chấm và đo](../../docs/EVALUATION_PROTOCOL.md)

Trước khi gọi mô hình, xác nhận quyền sử dụng, phiên bản và cấu hình từng mô hình, giới hạn độ dài, chi phí và nơi lưu kết quả. Rà riêng các ca biên của pilot. Chỉ gửi input, không gửi bảng tham chiếu. Đo tỷ lệ lỗi định dạng, chi phí, độ trễ, số câu các mô hình đồng thuận và bất đồng. Chỉ mở rộng nhóm đã kiểm chứng.

Đã đối chiếu cả 24 mã SHA-256 đầu ra trong môi trường Python 3.12.16 mới chỉ cài requirements-p1.txt. Lần thiết lập đầu kế thừa PYTHONPATH nên thiếu pyarrow sau khi tách. Đã bỏ biến này trước khi cài và dựng thành công. Không có thay đổi trong data/balanced.
