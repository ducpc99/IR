# Kiểm định dữ liệu P1 · R0 và R1 · 17/12/2026

Đối chiếu bốn tệp trong [bản gốc của Tuấn](https://github.com/hoanganhUET/IR/tree/f495efa985dc994737126de2b05a468d3592c092/data/balanced) với mã đối tượng Git trước khi đọc. [Manifest](manifest.json) lưu SHA-256, kích thước, phiên bản Python và hạt giống do nguồn báo cáo. Không chỉnh dữ liệu. Hai lần chạy trên cùng phiên bản Python cho kết quả giống nhau từng byte.

## Kết quả theo lĩnh vực

| Lĩnh vực | Trắc nghiệm | Không có lựa chọn |
|---|---:|---:|
| Toán | 0 | 6.000 |
| Vật lý | 6.000 | 0 |
| Sinh học | 6.000 | 0 |
| Hóa học/STEM | 6.000 | 0 |
| Y học | 4.000 | 2.000 |

- 30.000 ID riêng biệt, 30.000 câu hỏi khác nhau khi chuyển sang chữ thường và gộp khoảng trắng. Từng tập khớp báo cáo nguồn với 24.000 / 3.000 / 3.000 dòng. Không phát hiện lỗi theo các kiểm tra cấu trúc trong chương trình.
- 22.000 câu trắc nghiệm có 3–10 phương án. Có 2.157 câu có đáp án sau D. Bộ chấm cần hỗ trợ A–J và kiểm tra giới hạn riêng từng câu.
- 24 câu OpenSciReasoning có lựa chọn trùng sau khi bỏ phân biệt hoa thường và khoảng trắng hai đầu. Ví dụ osr:physics:996625 có r/R và R/r, osr:biology:13362 có AA, Aa, aa. Giữ nguyên ký hiệu. Không tự gộp hoặc loại câu.
- 16.000 câu đến từ OpenSciReasoning. Vật lý, Sinh học và Hóa học/STEM đều hoàn toàn trắc nghiệm. Nên báo cáo hiệu năng theo nguồn và dạng câu.
- 8.000 câu không có lựa chọn gồm cả 534 câu PubMedQA trả lời bằng nhãn. Chưa có trường độ khó trong bản xuất.

[Báo cáo chi tiết](audit_before.json) gồm bảng tập/lĩnh vực/nguồn/dạng, phân bố vị trí theo số phương án, độ dài theo ký tự và danh sách ID cần xem. Phân vị dùng thứ hạng làm tròn lên. Độ dài câu hỏi chưa cộng các lựa chọn.

## Tái lập tại thư mục gốc

Dùng Python 3.10 trở lên, thư viện chuẩn, giữ tệp nguồn với xuống dòng LF. Dùng cùng phiên bản Python trong manifest để so sánh toàn bộ kết quả.

```bash
python scripts/audit_ducpc.py --output /tmp/ir-r01
diff -ru reports/ducpc/manifest.json /tmp/ir-r01/manifest.json
diff -ru reports/ducpc/audit_before.json /tmp/ir-r01/audit_before.json
```

## Phạm vi kết luận

R0–R1 xác nhận phiên bản và cấu trúc. Chưa xác nhận đáp án chuyên môn, trùng ngữ nghĩa, rò rỉ với tập đánh giá ngoài hoặc độ chính xác bộ chấm. R2 cần kiểm tra các cặp gần trùng giữa ba tập và đối chiếu dữ liệu giữ riêng khi có đủ tệp. Không dùng kết quả R1 làm căn cứ duy nhất để chạy toàn bộ mô hình.
