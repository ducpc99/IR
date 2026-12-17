# Quy trình đánh giá P1 · RC1

## Đơn vị quan sát

Một dòng cho mỗi lần gọi của một câu, một phiên bản mô hình và một cấu hình. Bảng câu queries.jsonl là dữ liệu nội bộ có đáp án. Bảng mô hình và bảng kết quả dùng danh mục trường ở [R6](../reports/ducpc/R6.json). Khóa lượt chạy gồm run_id, query_id, model_id, model_revision, configuration_id. Mọi lần thử lại phải có mã riêng. Giữ cả lượt lỗi và lượt sai, đánh dấu trước quy tắc chọn lần hợp lệ khi tổng hợp.

## Đầu vào và đáp án

Chỉ gửi giá trị input từ pilot_requests.jsonl. query_id dùng kết nối phía điều phối. Không gửi bản ghi nguồn hoặc bảng đáp án. Nếu kiểu câu chưa hỗ trợ, không gửi trong RC1. Chương trình chấm dùng grade(source_row(q), response), nhập source_row từ scripts.p1.pilot và grade từ scripts.p1.evaluation.

- choice_rc1 dùng chữ A–J trong giới hạn lựa chọn, hoặc văn bản chính xác. Ưu tiên chữ cái khi trùng ký hiệu. Nếu dùng chỉ số từ giao diện khác, cấu hình rõ zero hoặc one, không đoán. Giữ nguyên thứ tự cho mọi mô hình.
- number_rc1 dùng hữu tỉ chính xác, chỉ chấp nhận dấu phẩy hàng nghìn đúng nhóm. Đơn vị tường minh và sai số chỉ cấu hình khi có tài liệu nguồn. Mặc định không quy đổi, sai số 0.
- label_rc1 yêu cầu ngữ cảnh kèm Question và một nhãn yes/no/maybe.
- boxed_math_rc1 chỉ dùng lời giải có một kết quả số đóng khung cuối. Không dùng cho chứng minh, biểu thức tổng quát hay bài cần xem xét miền. Bộ so sánh đa thức thử riêng chỉ nhận đồng nhất thức hữu tỉ một biến trên toàn trục thực, không chia cho biến, không chạy mã tùy ý.
- MedQuAD và NCERT chưa tự chấm. Đề xuất hai người độc lập đánh dấu đúng/sai/chưa đủ bằng chứng theo từng tiêu chí. Với chứng minh, kiểm tra giả thiết, tính đúng từng phép suy luận, miền và kết luận. Với câu mở, đánh dấu từng ý bắt buộc, mâu thuẫn và khẳng định không có căn cứ. Thiếu ý thiết yếu hoặc có sai lầm trọng yếu thì không đạt. Bất đồng chuyển chuyên gia. Đóng băng tiêu chí trên tập phát triển trước khi áp dụng kiểm thử.

## Tổng hợp

Chỉ status ok có passed và score nhị phân. Tách timeout, api_error, invalid_response, invalid_gold, unsupported, evaluator_error, truncated. Báo độ phủ và tỷ lệ lỗi từng loại bên cạnh độ chính xác trên lượt hợp lệ. Khi so hai mô hình, báo cả trên phần giao hợp lệ. Chi phí API theo triệu token đầu vào và đầu ra với bảng giá có ngày. Hạch toán GPU riêng theo tài nguyên đo được. Không đo được thì null.

## Mô hình động

Giữ ngoài tập học từng mô hình hoặc toàn bộ một họ, kể cả các cấu hình cùng phiên bản. Với mô hình mới chỉ dùng thông tin có sẵn ở mức 0 và các tiền tố 10, 50, 100 của probe_order ở mức khác. Loại câu thăm dò và nhóm biến thể khỏi tập học nếu thiết kế yêu cầu độc lập. Khi thêm hoặc đổi phiên bản, tạo khóa mới, lưu thời điểm và chi phí làm hồ sơ. Khi xóa, lọc tập khả dụng ở thời điểm định tuyến, giữ lịch sử. Không dùng câu kiểm thử để chọn ngưỡng hoặc thăm dò.

Đo Hit@K, độ bao phủ tối đa của cả tập mô hình, tỷ lệ thu hẹp, chi phí thăm dò và độ trễ. Báo kết quả theo nguồn và trung bình đều theo lĩnh vực. Mức độ bất đồng chỉ tính sau thực nghiệm trên tập tham chiếu cố định. Chất lượng trả lời cuối do P2 được đánh giá riêng.
