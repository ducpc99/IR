# Tái lập RC1

Chạy tại thư mục gốc nhánh ducpc trên Linux, Python 3.12.16, LF. Tệp gốc đã có trong Git. Thư viện ngoài cho R2 là pyarrow 26.0.1. requirements.txt dành cho quá trình thu thập trước đây. Không cần chạy lại bộ thu thập.

```bash
set -eu
unset PYTHONPATH
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-p1.txt
mkdir -p data/holdouts
rev=ff9a99e109b97d08046e4efb410694e3b25dd112
for s in full sub_10 robustness; do
  dest="data/holdouts/ir-$s.parquet"
  if [ ! -e "$dest" ]; then
    curl -fLsS "https://huggingface.co/datasets/RouteWorks/RouterArena/resolve/$rev/data/$s-00000-of-00001.parquet" -o "$dest.tmp"
    mv "$dest.tmp" "$dest"
  fi
done
python -m unittest discover -s tests -v
python -m scripts.p1.build data/rc1
diff reports/ducpc/checksums.json data/rc1/checksums.json
python -m scripts.p1.build data/rc2
diff -qr data/rc1 data/rc2
```

Mặc định kiểm mã băm RouterArena trước khi xử lý, dựng trong thư mục tạm rồi đổi tên. Không ghi đè đích cũ. Nếu không tải được, dùng đích riêng với --internal-only để chẩn đoán, không coi đó là bản RC1. Không đổi các tệp nguồn hoặc tệp checksums để bỏ qua lỗi. Các dòng FAIL trong nhật ký kiểm thử mô phỏng lỗi mạng phải được phân biệt với kết quả cuối unittest.

## Tệp sau khi chạy

- queries.jsonl chứa đáp án nội bộ. Chỉ gửi input từ pilot_requests.jsonl. pilot.json chứa mã chọn và mã thăm dò.
- metadata.jsonl, review.jsonl, expert.jsonl, pairs.jsonl, pending.json, groups.json và conflicts.json phục vụ kiểm tra. Mở human_review.csv trên bản sao riêng để điền, không thay đổi bản đã đóng băng.
- plan_A.txt, plan_B.txt, plan_C.txt và distributions.json là các phương án phân tích. mock/ chỉ dùng kiểm thử.
- So sánh SHA-256 từng tệp trong checksums.json. Thử lỗi ở bước dựng phải dừng trước lúc công bố. Khi thay đổi dữ liệu tạo đích mới, kiểm tra hồi quy và so ID.

## Kiểm kê bổ sung tùy chọn

Không tham gia dựng RC1. Dùng thư mục mới trống, đọc theo khoảng byte của cùng phiên bản. Kích thước và mã băm trong [intake.json](../reports/ducpc/intake.json). Tệp inventory chỉ ghi mã và lý do cách ly.

```bash
set -eu
unset PYTHONPATH
mkdir data/intake_rc
rev=4fc66ae8ebca85ae373c2cea343afa7108085e18
for n in 0 9000000000 18000000000 26000000000; do
  curl -fsSL --max-filesize 4194304 --range "$n-$((n+4194303))" "https://huggingface.co/datasets/nvidia/Nemotron-SFT-Science-v2/resolve/$rev/vendor.jsonl" -o "data/intake_rc/$n.part"
done
python -m scripts.p1.intake data/intake_rc data/intake_rc
diff reports/ducpc/intake.json data/intake_rc/intake.json
```
