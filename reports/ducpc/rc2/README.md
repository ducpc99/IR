# Route Viettel · RC2 ngày 17/12/2026

**PARTIAL · chỉ dùng kiểm thử kỹ thuật.** Giữ [RC1](https://github.com/ducpc99/IR/tree/99bfb52c3478a1cc402414a2a7d9f92100f7b004) bất biến. Không có câu mới đã được chuyên gia xác nhận, không có phép đo trên mô hình thật. Không nhập dữ liệu mới vào train, validation hoặc test. Chưa cấp phép chạy lớn.

## Kết quả

| Môn | RC1 | Đề xuất khôi phục | Mở mới | Tổng kỹ thuật | Trắc nghiệm sau |
|---|---:|---:|---:|---:|---:|
| Vật lý | 5.670 | 10 | 300 | 5.980 | 94,98% |
| Sinh học | 5.761 | 14 | 73 | 5.848 | 98,75% |
| Hóa học/STEM | 5.879 | 0 | 191 | 6.070 | 96,85% |
| Toán | 2.820 | 551 | 0 | 3.371 | 0% |
| Y học | 4.489 | 0 | 0 | 4.489 | 88,10% |
| Tổng | 24.619 | 575 | 564 | 25.758 | 82,65% |

Trắc nghiệm từ 21.265/24.619 (86,38%) thành 21.289/25.758 nếu nhận toàn bộ đề xuất. Ba môn đầu ban đầu toàn trắc nghiệm. Tỷ lệ mới chịu ảnh hưởng của cả việc khôi phục Toán. Nguồn và dạng câu cùng thay đổi nên chưa thể suy ra tác động riêng của dạng câu. Chưa có phân bố truy vấn thực tế của Viettel.

Không sửa, rút hay xóa bản gốc. 4.806/5.381 câu cũ còn giữ lại để xét. Trong 1.298 câu mở được chọn đối chiếu, 734 chờ tiêu chí chấm. 300 câu khảo sát tách riêng. 25.758 là số ID có đường chấm kỹ thuật dự kiến. Không suy ra tỷ lệ chấm được trên phản hồi thật.

## Biên bản từng vòng

Mỗi báo cáo JSON cùng tên vòng chứa số đo. Liên kết dẫn tới thay đổi mã và kiểm thử.

- [R9](https://github.com/ducpc99/IR/commit/e40f7a3e5ff6dbc36656c67f2e12bcd68fbecdab) · PARTIAL. Tải so_openq ngày 17/12, bản và SHA trong R9.json. 150.644 dòng, 132.081 liên kết thô khác nhau. Loại khỏi khung chọn 70.689 dòng thiếu thông tin hoặc liên kết không hợp lệ và 18.862 dòng lặp. 61.093 dòng còn lại. Chọn luân phiên chủ đề con theo mã băm với hạt 20261218, 100 câu mỗi môn. 21/300 đáp án ngắn tối đa 40 ký tự. Chưa đọc độc lập 45 câu đầu. Đã tiếp tục khảo sát tự động, không dùng tỷ lệ này dự báo chất lượng.
- [R10](https://github.com/ducpc99/IR/commit/95fe9093ba1ead63256d90c366cced63eb2937dd) · PASS trong phạm vi sàng lọc từ vựng. Lọc dấu hiệu thiếu ngữ cảnh, nội dung ngoài phạm vi và câu cần giải thích. Cờ có thể giao nhau. 900 câu đầu và 398 câu bổ sung ở R13 được so với nhau, khảo sát, 30.000 câu gồm cả phần câu hỏi PubMedQA và ba tệp RouterArena. Chỉ mục cặp từ, Jaccard từ 0,6 hoặc cùng khuôn theo RC1. Cả hai đợt có 0 cặp cảnh báo. Kiểm tra thêm trùng văn bản tại R15. Có thể bỏ sót diễn đạt lại, chưa hiệu chỉnh ngưỡng mới bằng nhãn người.
- [R11](https://github.com/ducpc99/IR/commit/e03eea4df86c567a5b2eb495c114828189362071) · PARTIAL. Đối soát đủ 5.381 ID. Giữ 707 ca chỉ có cờ cặp, 955 ca kèm thiếu bộ chấm và 2 ca đa lỗi nội dung. Giữ 19 nghi thiếu hình/bảng và 5 lỗi dấu toán. 12 cặp ngoài chưa phân xử gồm 10 câu dẫn chung và 2 biến thể số. Không cộng các cặp vào số ID. Đọc liên kết từ pairs.jsonl của RC1.
- [R12](https://github.com/ducpc99/IR/commit/986a52e9433217779b3384c1a6e7a303b3546e68) · PARTIAL. Đọc được 27/100 MATH phát triển và 551/2.137 MATH chỉ thiếu bộ chấm. Gồm 550 số và một tập hữu hạn. Thêm 24 ca trắc nghiệm phân biệt hoa thường. Không coi việc tách được đáp án là bằng chứng đáp án đúng. Chấm chính xác bằng hữu tỉ, căn đơn và bảng đổi đơn vị giới hạn. Không suy sai số. Đa thức chỉ thử riêng. Thuật ngữ lệch danh sách phải chuyển duyệt, điểm null. NCERT, MedQuAD và lời giải dài còn chờ tiêu chí riêng.
- [R13](https://github.com/ducpc99/IR/commit/b0512db585c0d7378a893f9ad827c762e316b924) · PARTIAL. Sửa lỗi gỡ dấu sao đơn, chỉ bóc cặp in đậm hoàn chỉnh. Thống kê R12.json hiện tại đã tính lại. Đợt đầu có 166 câu đọc được, bổ sung 398 theo cùng tiêu chí, giới hạn 300 mỗi môn. 182/564 câu dùng thuật ngữ, 191 đại lượng và 191 số. Sinh học thiếu 27 so với mốc 100, chưa nhập nguồn dự phòng. Cần xác minh quyền và đáp án độc lập trước khi bổ sung.
- [R14](https://github.com/ducpc99/IR/commit/d14cb51c74d9a9acf3d1eb4e9c56e45c6b14cb0b) · PASS giả lập, BLOCKED chạy thật. 150 ID train cũ và 90 ID dự thảo mới tách khỏi 100 thăm dò. 240 đáp án mẫu đúng theo bộ chấm, 110 sai có chủ đích, 130 phản hồi không hợp lệ, 80 quá hạn, 80 bị cắt và 80 lỗi API giả lập. Giá, thời gian và token chưa đo. Không dùng kết quả giả làm nhãn P1.
- R15 · PASS kỹ thuật, PARTIAL phát hành. scripts/rc2/build.py và tests/test_rc2_build.py kiểm tra đầu vào, sổ ID, chỉ số, tham chiếu, ánh xạ dòng nguồn, tách trường đầu vào và ma trận. 77 kiểm thử qua. Hai lần dựng sạch khác hạt băm Python cho 28 tệp giống từng byte. Lỗi giữa chừng dọn thư mục tạm, chạy lại từ đầu. R15.json ghi SHA-256 của 27 tệp còn lại.

## Tái lập nội bộ

Từ gốc dự án, dùng Python 3.12.16 và pyarrow 26.0.1. Theo [hướng dẫn RC1](../../../docs/REPRODUCIBILITY.md) đến hết bước lấy ba tệp RouterArena. Sau đó chạy trong thư mục làm việc chưa có hai đích đầu ra.

```bash
set -eu
python -m scripts.p1.build data/repro1
mkdir -p data/new
if [ ! -e data/new/so.jsonl ]; then
  url=$(python -c 'from scripts.rc2.source import SOURCE; print(SOURCE)')
  curl -fLsS "$url" -o data/new/so.tmp
  mv data/new/so.tmp data/new/so.jsonl
fi
python -m unittest discover -s tests
PYTHONHASHSEED=1 python -m scripts.rc2.build data/final1
PYTHONHASHSEED=2 python -m scripts.rc2.build data/final2
diff -qr data/final1 data/final2
diff reports/ducpc/rc2/R15.json data/final1/R15.json
```

Nguồn [NVIDIA Nemotron-RL-Science-v1](https://huggingface.co/datasets/nvidia/Nemotron-RL-Science-v1/blob/cc485d0ec5b53d430a43c756db0a4d6f00dc4cee/README.md) có xử lý tự động từ Stack Exchange. Tệp khai báo CC BY-SA 4.0. Truy ngược theo line (từ 1), uuid và link để kiểm tra người hỏi, người trả lời, phiên bản, ghi công và thay đổi trước mọi phân phối. Không công khai tệp nguồn, nội dung đã tách, tên người dùng hoặc phản hồi. Chỉ dùng mã và báo cáo tổng hợp trên GitHub.

## Bàn giao

1. Tuấn đối chiếu survey_first.csv với survey.jsonl theo uid. Xác minh 15 câu mỗi môn trước khi quyết định tiếp tục nguồn. Đối chiếu priority.csv với supplement.jsonl. Người duyệt giải độc lập trước khi xem gold, ghi căn cứ và tên người duyệt. Nếu thiếu ngữ cảnh, sai đáp án, sai đơn vị, mơ hồ, trùng hoặc chưa rõ quyền, ghi REVIEW kèm lý do. Chỉ xác nhận VERIFIED sau khi giải quyết mọi cờ. Phiếu không tự mở quyền chạy.
2. Đức kiểm tra ledger.jsonl, nối restored.jsonl với bản gốc theo ID. Giữ riêng 400 phiếu RC1, audit_new.csv (120) và audit_restore.csv (105, loại 27 ca phát triển). Mẫu kiểm toán lấy ngẫu nhiên theo mã băm trong từng tầng với xác suất n/N. Có thể giao danh sách ưu tiên. Dùng người khác, không gộp phiếu hay cộng số người duyệt. Khi có kết quả, tính tỷ lệ theo trọng số N của tầng và khoảng tin cậy phù hợp lấy mẫu không hoàn lại. Chưa có kết quả kiểm duyệt.
3. Hoàng Anh kiểm tra mock_inputs.jsonl nội bộ chỉ có trường input. draft.json chứa thứ tự tương ứng, danh sách approved rỗng. Chỉ sau khi duyệt quyền, câu, cấu hình và ngân sách mới tạo danh sách chạy riêng. Thử 15 câu × 2 mô hình trước. Dừng cả nhóm khi lộ đáp án, sai ánh xạ hoặc sai đơn vị hệ thống. Xác minh phản hồi thật độc lập, báo nhận sai, bác sai, bỏ chấm và mẫu số theo dạng. Sau đó mới xét tối đa 240 × 3. Chưa huấn luyện P1.
