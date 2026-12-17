# Route Viettel · RC3 · 17/12/2026

**PARTIAL. Chỉ kiểm thử ngoại tuyến.** Hoàn tất dựng bản kỹ thuật, chưa có hồ sơ duyệt độc lập. Danh sách được phép chạy thật rỗng. Không gửi dữ liệu đến model, không đo chất lượng Router P1. Chưa cấp phép G3 hay G4.

## Phạm vi

Đầu vào là [RC2](https://github.com/ducpc99/IR/tree/4225834d39bd446a0eb79f4c50442bb2e2dadb3b) và RC1 nguyên trạng. Sổ theo dõi 31.298 ID gồm 30.000 bản gốc và 1.298 bản khảo sát mở rộng đã chọn để so trùng. Khung kỹ thuật RC2 có 25.758 ID. Giữ riêng 75 cảnh báo và 28 ca phát triển. Không tự phục hồi 4.806 và 734 ca chờ trước đó. Không xóa dữ liệu nguồn.

| Môn | RC2 | RC3 kỹ thuật | Trắc nghiệm | Câu bổ sung còn lại |
|---|---:|---:|---:|---:|
| Toán | 3.371 | 3.338 | 0 | 0 |
| Vật lý | 5.980 | 5.968 | 5.678 | 290 |
| Sinh học | 5.848 | 5.845 | 5.774 | 71 |
| Hóa học/STEM | 6.070 | 6.022 | 5.843 | 179 |
| Y học | 4.489 | 4.482 | 3.954 | 0 |
| Tổng | 25.758 | 25.655 | 21.249 | 540 |

Tỷ trọng trắc nghiệm tăng từ 82,65% lên 82,83%. Riêng Sinh học còn thiếu 29 câu kỹ thuật so với mốc 100 câu mở, chưa tính loại khi duyệt. Giữ nguyên nhãn nguồn SciQ cho 2.000 bản, 1.992 bản trong khung kỹ thuật. Chưa thẩm định chủ đề từng bản. Các tập kỹ thuật gồm 20.086 train, 2.507 validation, 2.522 test và 540 bổ sung chưa chia. Không điều chỉnh test RC1 hay dùng các ca test khôi phục để tinh chỉnh.

## Kết quả và giới hạn theo vòng

Từng vòng có báo cáo JSON cùng số, mã tại scripts/rc3 và kiểm thử tests/test_rc3_*.py.

- [R16](https://github.com/ducpc99/IR/commit/6973fdffb7c011cd2a19cc8e71c2a5b5cce778fa) · PASS hồi quy kỹ thuật. Đọc lại 191 số và 191 đại lượng mới. Với se:physics:543416, 2,09 kg so với 2,1 kg chuyển từ sai sang chờ duyệt, điểm null. Đổi đơn vị theo bảng RC2 trước khi so. Sai số tuyệt đối tính theo đơn vị chuẩn, tương đối theo trị tuyệt đối tham chiếu, làm tròn theo bước dùng quy tắc nửa ra xa 0. Chỉ dùng khi có căn cứ cho từng ID. Chưa phê duyệt bất kỳ ngưỡng nào. Chính sách mới áp dụng cho nguồn bổ sung. Câu số RC1 giữ nguyên giao thức cũ.
- [R17](https://github.com/ducpc99/IR/commit/a7c6a84a88f34403f0df4f426685caa680c85a02) · PARTIAL. Đổi các trường chứa đáp án, nguồn và ID không làm thay đổi đầu vào của 25.758 câu. Giữ 19 trùng thuật ngữ, 12 nghi liệt kê phương án và 44 có cụm “solution is”. Cụm này cũng có thể nói về dung dịch. Cảnh báo là lý do kiểm tra, chưa chứng minh lộ đáp án. Chưa xác minh các trường hợp diễn đạt lại.
- [R18](https://github.com/ducpc99/IR/commit/2d05d3019f37fc14644e56dcc2badd8deebc2c6b) · PASS định tuyến. registry.score nhận hàng từ leakage.candidates. Toàn bộ 25.758 tham chiếu đi qua bộ chấm chung, gồm 550 số và 1 tập hữu hạn MATH khôi phục. So RC1 trên đáp án tham chiếu và phản hồi mơ hồ cho 24.619 ID, không thấy thay đổi. Kiểm tra này không ước lượng độ chính xác trên câu trả lời thực.
- [R19](https://github.com/ducpc99/IR/commit/c691302477e438630abad1d1c4332e714244fd7c) · PARTIAL. Phát lại 720 lượt giả lập, giữ nguyên trạng thái và điểm. 90 ca thử riêng gồm 31 sai thứ nguyên bị bác, 26 khác giá trị chưa có quy tắc và 33 khác thuật ngữ chuyển duyệt. 26 ca số còn được thử riêng với giả định chính xác tuyệt đối chỉ trong kiểm thử. Chưa có 90 nhãn sai độc lập. Journal lưu khóa lượt thử, không cộng hai lần khi ghi trùng, giữ chi phí các lần thử và chọn kết quả đầu tiên ngoài nhóm lỗi có thể thử lại. Đã thử đóng và mở lại SQLite. Chưa thử với nhà cung cấp thật.
- [R20](https://github.com/ducpc99/IR/commit/386932d6663b46edf28e15c07cdd99cb709a4b0e) · BLOCKED xác nhận chuyên môn. Đã lập phiếu cho 150 câu cũ và 90 câu mới. 7 cảnh báo và một ca phát triển khiến 232/240 còn trong khung kỹ thuật. Trong 15 ID kết nối có se:physics:223972 trùng thuật ngữ. 24 ID thuộc cả hai danh sách ưu tiên và hậu kiểm mới cần người đọc khác. Chưa có phiếu hoàn thành.
- [R21](https://github.com/ducpc99/IR/commit/d61e4c392ac83b79a03b78027d545f271e7e965a) · PASS thống kê mô tả. distribution_diff.json phân tách RC1, thêm khôi phục, RC2, RC3 và tập được duyệt. Độ dài tính bằng ký tự đề, vị trí đáp án bắt đầu từ 1. Chưa có phản hồi thực để đo tỷ lệ bỏ chấm. Không suy rộng sang lưu lượng Viettel.
- [R22](https://github.com/ducpc99/IR/commit/a191d6acc82eb59d489a78219492ecef317cf029) · PARTIAL. Còn 24.569 câu RC1, 546 khôi phục và 540 bổ sung. Giữ ngoài khung mọi cặp REVIEW, gồm 12 liên kết RouterArena. Không bổ sung nguồn mới. Chưa xác nhận chuyên môn và quyền sử dụng từng bản.
- R23 · PASS kỹ thuật, PARTIAL phát hành. 91 kiểm thử qua. Hai lần dựng RC3 từ cùng đầu vào đóng băng, khác PYTHONHASHSEED, cho 20 tệp giống từng byte. R23.json lưu mã băm 19 tệp còn lại. Kiểm tra độc lập từ bản gốc và tệp bổ sung về ID, chỉ số đáp án, đề trùng chính xác xuyên tập, cờ và phép nối nguồn. Không phải thẩm định thủ công.

## Dựng lại

Dùng Python 3.12.16 trên Linux. Theo [hướng dẫn RC2](../rc2/README.md) để chuẩn bị data/repro1 và data/final1. Từ gốc repo, chạy với đích chưa tồn tại.

```bash
set -eu
python -m unittest discover -s tests
PYTHONHASHSEED=1 python -m scripts.rc3.build data/rc3final1
PYTHONHASHSEED=2 python -m scripts.rc3.build data/rc3final2
diff -qr data/rc3final1 data/rc3final2
diff reports/ducpc/rc3/R23.json data/rc3final1/R23.json
```

Không tải tệp sinh cục bộ chứa câu hỏi, đáp án hoặc thông tin người duyệt lên GitHub. Gói ngoài chỉ cung cấp báo cáo và ID. Các đường dẫn dưới đây tính từ thư mục đầu ra.

## Điều kiện mở lại

1. Tuấn kiểm tra nguồn và ghi công, lấy 45 ID từ data/final1/survey_first.csv cho người đọc theo môn. Chỉ chuyển các môn đủ căn cứ sang xét tiếp. Không gộp 400 mẫu RC1, 120 mẫu mới, 105 mẫu khôi phục hay danh sách ưu tiên để tính tỷ lệ lỗi.
2. Cấp blind_local.jsonl cho người duyệt được phép trong môi trường nội bộ, giữ kín đáp án và các quyết định trước đó. Sao chép decisions.csv sang khu vực riêng, ghi lời giải độc lập trước khi đối chiếu gold. Ghi căn cứ về độ chính xác, đơn vị, thuật ngữ, quyền dùng, rò rỉ và người phân xử. Dùng review_queue.jsonl để điều phối sau lượt đọc mù.
3. Đức kiểm tra các cảnh báo trong leakage_review.jsonl, đóng băng quy tắc có bằng chứng, kiểm thử lại trên đối chứng độc lập. Không tính các ca đã phát triển quy tắc vào tập kiểm định. Đánh giá riêng nhận sai, bác sai, tỷ lệ bỏ chấm và mẫu số.
4. Hoàng Anh xác minh model, phiên bản, cấu hình, ngân sách và hạ tầng. RC3 không tự nhập phiếu hoặc kích hoạt chạy thật. Chỉ lập danh sách chạy bằng một quyết định mới có kiểm tra quyền, phê duyệt và phiên bản. Tối đa 15 × 2 cho đợt đầu. Dừng cả nhóm khi có lỗi hệ thống. Chỉ xem xét mở rộng sau đối soát phản hồi thật.
