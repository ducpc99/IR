Đề tài liên quan đến phần Intelligent Routing của Token Factory, bao gồm:
1. Thuật toán để điều phối, chọn ra Provider cung cấp tốt nhất
2. Thuật toán điều phối request đến model tương ứng với độ phức tạp của câu hỏi (cần fine tune 1 mô hình nhỏ để ra quyết định)

Đề tài Benchmark LLM
LLM Benchmark Engine – Hệ thống đánh giá hiệu năng và chất lượng mô hình AI
Hệ thống không chỉ thực hiện benchmark mà còn có khả năng dự đoán hiệu năng và đề xuất cấu hình triển khai tối ưu.
1. Performance Benchmark: Triển khai model thực tế rồi đo input/output throughput, TTFT, TPOT, latency, concurrency, GPU utilization.
2. Performance Prediction: Chưa cần triển khai đầy đủ, nhập GPU + model + vLLM config + workload rồi dự đoán hiệu năng bằng simulator hoặc predictive model.
3. Model Quality Evaluation: Đánh giá model trên public benchmark và tập dữ liệu nội bộ, đồng thời kiểm tra sự suy giảm chất lượng khi thay đổi quantization hoặc serving config

Định hướng đã bàn:
+ Lấy các dataset liên quan đến toán học, vật lý, sinh học, y tế...
Tham khảo các bài liên quan
+ RouterArena: An Open Platform for Comprehensive Comparison of LLM Routers
+ The Routing Plateau: Understanding the Accuracy Limits of LLM Routers
+ gsm8k, MATH & SVAMP & GSM-HARD
+ UGPhysics, PHYSICS
+ ...
Để biết phải lấy các dataset nào?

---

## Các lệnh thiết lập & chạy cào Dataset (Nhóm 1: Domain A–H)

### 1. Thiết lập & kích hoạt môi trường ảo (`.venv`)
```bash
# Tạo mới .venv (nếu chưa có) và cài pip + thư viện không cần sudo/apt
python3 -m venv --without-pip .venv
pip --python .venv/bin/python install pip -r requirements.txt

# Kích hoạt môi trường mỗi khi mở terminal mới
source .venv/bin/activate
```

### 2. Kiểm tra danh mục, Dry-run & Unit test
```bash
# Xem toàn bộ 61 cấu hình dataset (8 nhóm A–H), key, độ khó và trạng thái gated
python scripts/crawl_domain_datasets.py --list

# Xem trước kế hoạch tải Giai đoạn 1 (không kết nối mạng)
python scripts/crawl_domain_datasets.py --stage 1 --dry-run

# Chạy bộ unit test kiểm tra registry & normalizer
python -m unittest discover -s tests -v
```

### 3. Các lệnh cào & chuẩn hóa dữ liệu
```bash
# Chạy thử nhanh Giai đoạn 1 (Core STEM), giới hạn 200 mẫu/split, bỏ qua repo gated và gộp file
python scripts/crawl_domain_datasets.py --stage 1 --max-samples 200 --skip-gated --merge

# Tải đầy đủ Giai đoạn 1 (Toán, Vật lý, Sinh học, Y tế lõi)
python scripts/crawl_domain_datasets.py --stage 1 --skip-gated --merge

# Tải theo nhóm lĩnh vực tự chọn
# Các domain hợp lệ: math, physics, biology, medicine, chemistry_stem,
#                    coding, reasoning_instruction_tools_longctx, law_finance_social_safety
python scripts/crawl_domain_datasets.py --domains math physics biology medicine --merge
python scripts/crawl_domain_datasets.py --domains coding reasoning_instruction_tools_longctx --merge

# Tải chỉ định một vài dataset cụ thể hoặc lọc theo độ khó (easy | medium | hard)
python scripts/crawl_domain_datasets.py --datasets gsm8k math_500 ugphysics humaneval ifeval
python scripts/crawl_domain_datasets.py --domains math --difficulties hard

# Tải toàn bộ 8 nhóm A–H (kèm HF_TOKEN cho các repo gated: GPQA, LAB-Bench, HLE, WildGuardMix)
export HF_TOKEN=hf_xxxxxxxxxxxxx
python scripts/crawl_domain_datasets.py --merge

# Tải lại từ đầu (ghi đè dataset đã tải, ví dụ sau khi bỏ giới hạn --max-samples) và lưu thêm bản raw
python scripts/crawl_domain_datasets.py --stage 1 --overwrite --save-raw --merge
```

### 4. Kết quả đầu ra (`data/domain/`)
* `data/domain/<domain>/<dataset_key>/normalized.jsonl` — dữ liệu chuẩn hóa thống nhất.
* `data/domain/<domain>/<dataset_key>/metadata.json` — thống kê số bản ghi, phân bố độ khó, trạng thái tải.
* `data/domain/manifest.json` — báo cáo tổng hợp toàn đợt chạy.
* `data/domain/all_normalized.jsonl` — file gộp toàn bộ (đã tự khử trùng lặp khi dùng `--merge`).

