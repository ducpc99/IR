# Phương pháp tạo bản ứng viên P1

## Quy tắc và đơn vị phân tích

Giữ nguyên [mốc f495efa9](https://github.com/ducpc99/IR/tree/f495efa985dc994737126de2b05a468d3592c092/data/balanced) và chạy [hồ sơ ban đầu](../reports/ducpc/manifest.json) trước khi xử lý. Mỗi quyết định nối bằng ID. Đọc metadata.jsonl để xem cờ đầu vào. review.jsonl ghi toàn bộ lý do tạm giữ, queries.jsonl gồm các ID còn lại. Cờ có thể trùng nhau. Không cộng trực tiếp số cờ để suy ra số bản ghi.

## Sàng lọc

- [R2](../reports/ducpc/R2.md) tạo bảng chỉ mục theo câu NFKC, khuôn và cặp từ. Với Jaccard tối thiểu t, hai tập phải giao ít nhất ceil(t × kích thước tập lớn). Vì thế các tiền tố có độ dài n − ceil(tn) + 1 theo cùng thứ tự tần suất có ít nhất một phần tử chung nếu đủ ngưỡng. So lại chính xác trên tập ứng viên, giảm số cặp cần tính. Không bảo đảm bắt được diễn đạt khác từ vựng. Bảng pairs.jsonl chứa chỉ số ngoài bắt đầu từ 0, score null nếu không đạt mức lưu 0,5. REVIEW khi trùng chuẩn hóa, trùng khuôn hoặc vượt hay bằng ngưỡng hiệu chỉnh. Các trường hợp còn lại chỉ ghi LOG. Không xác nhận tự động rằng các câu cùng khuôn có cùng ý nghĩa. Kiểm tra ngoài theo Question của [RouterArena](https://huggingface.co/datasets/RouteWorks/RouterArena/tree/ff9a99e109b97d08046e4efb410694e3b25dd112), không dùng nhãn dự đoán ngoài, chưa so toàn bộ ngữ cảnh. Tệp all_normalized lịch sử không có trong bản xuất.
- [R3](../reports/ducpc/R3.md) dùng quy tắc về cấu trúc và dấu hiệu thiếu ngữ cảnh. Giữ nhãn gốc cho báo cáo so sánh, thêm nhãn phân tích cho SciQ. Giá trị null không được xem là mức độ dễ.
- [R4](../reports/ducpc/R4.md) đánh giá ảnh hưởng sàng lọc và phân tầng bằng số câu, ký tự và độ tập trung nguồn. Không chọn phương án bằng thành tích mô hình. Nguồn bổ sung chưa được xác nhận nên giữ ngoài.
- [R5](../reports/ducpc/R5.md) giữ ID khi không có cờ và có tham chiếu đọc được. Đáp án không được chèn vào câu gửi. [Giao thức](EVALUATION_PROTOCOL.md) quy định từ chối chấm khi mơ hồ.
- [R6](../reports/ducpc/R6.md) kiểm tra giao diện bằng dữ liệu giả, tách hoàn toàn dữ liệu đo thật. [R7](../reports/ducpc/R7.md) đọc lại tệp gốc và tệp xuất, kiểm tra khóa, tính nguyên vẹn, mẫu và ma trận mà không gọi logic chấm chính.

## Giới hạn suy luận

Đây là bộ kiểm tra kỹ thuật có thiên lệch chọn mẫu, chưa chứng minh cải thiện độ chính xác định tuyến. Các cặp đối chứng nhân tạo dùng để chọn mức sàng lọc có thể dễ hơn cặp thực. Không coi số cặp nghi ngờ là tỷ lệ rò rỉ. Không dùng tập test chỉnh bộ chấm hoặc lựa chọn model. Khi sửa lỗi đánh giá sau khi đã xem test, lập phiên bản mới và giữ tập xác nhận độc lập.
