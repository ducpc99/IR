## Danh sách Dataset đề xuất

> **Nguyên tắc chọn dữ liệu:** Trong cùng một lĩnh vực cần có đủ 3 tầng độ khó (**Dễ → Trung bình → Khó/Chuyên gia**) để mô hình router nhỏ học cách phân biệt độ phức tạp theo từng câu hỏi (tránh bẫy *Routing Plateau* chỉ phân loại theo domain) và để phát hiện rõ suy giảm chất lượng khi quantization.

### 1. Nhóm Domain & Capability Datasets
*Phục vụ: Train/Eval Router theo độ phức tạp câu hỏi + Model Quality Evaluation + Đo suy giảm Quantization.*

#### A. Toán học (Mathematics)
| Độ khó | Dataset | Nguồn / Hugging Face ID | Ghi chú |
| :--- | :--- | :--- | :--- |
| Dễ | **SVAMP** | `ChilleD/SVAMP` | Toán đố tiểu học có biến đổi cấu trúc câu. |
| Dễ | **GSM8K** | `openai/gsm8k` | Toán đố nhiều bước cơ bản (có sẵn split `train`/`test`). |
| Trung bình | **GSM-HARD** | `reasoning-machines/gsm-hard` | Thay số lớn hơn GSM8K; rất nhạy với lỗi tính toán & quantization. |
| Trung bình–Khó | **MATH** / **MATH-500** | `EleutherAI/hendrycks_math` / `HuggingFaceH4/MATH-500` | Có sẵn nhãn `Level 1`–`Level 5`, thuận lợi để phân tầng độ khó cho router. |
| Khó | **AIME** | `allenai/aime-2022-2025`, `HuggingFaceH4/aime_2024`, `math-ai/aime25` | Toán thi học sinh giỏi, đáp án số nguyên `000–999`, chấm tự động chính xác. |
| Khó | **OlympiadBench** | `Hothan/OlympiadBench` | Toán & Vật lý cấp Olympic (lọc nhánh text-only cho LLM text). |

#### B. Vật lý (Physics)
| Độ khó | Dataset | Nguồn / Hugging Face ID | Ghi chú |
| :--- | :--- | :--- | :--- |
| Dễ | **MMLU (Physics phổ thông)** | `cais/mmlu` (`conceptual_physics`, `high_school_physics`) | Trắc nghiệm khái niệm & vật lý THPT. |
| Dễ | **SciQ** / **AI2-ARC** | `allenai/sciq`, `allenai/ai2_arc` | Khoa học phổ thông, baseline cho tầng Dễ. |
| Trung bình | **MMLU (College Physics)** | `cais/mmlu` (`college_physics`) | Vật lý đại cương dạng trắc nghiệm. |
| Trung bình | **SciBench** | `xw27/scibench` | Bài tập tự luận đại học (Vật lý, Toán, Hóa) cần tính toán từng bước. |
| Khó | **UGPhysics** | `UGPhysics/ugphysics` | 5.520 bài vật lý đại học (13 môn), có pipeline chấm tự động MARJ. |
| Khó | **PHYSICS** | `yale-nlp/physics-verified` / GitHub `yale-nlp/Physics` | 1.297 bài đại học/sau đại học (Yale NLP, 6 chuyên ngành cốt lõi). |
| Khó | **PHYBench** | `Eureka-Lab/PHYBench` | Vật lý nâng cao–Olympic, đánh giá suy luận biểu thức ký hiệu. |

#### C. Sinh học (Biology)
| Độ khó | Dataset | Nguồn / Hugging Face ID | Ghi chú |
| :--- | :--- | :--- | :--- |
| Dễ | **MMLU (HS Biology)** / **SciQ** | `cais/mmlu` (`high_school_biology`), `allenai/sciq` | Kiến thức sinh học phổ thông. |
| Trung bình | **MMLU (College Biology)** | `cais/mmlu` (`college_biology`) | Sinh học đại học 4 lựa chọn. |
| Trung bình–Khó | **MMLU-Pro (Biology)** | `TIGER-Lab/MMLU-Pro` (lọc `biology`) | 10 lựa chọn, giảm đoán mò và nhạy với quantization. |
| Khó (PhD) | **GPQA Diamond** | `Idavidrein/gpqa` (gated, lọc Biology) | Câu hỏi trình độ tiến sĩ ("Google-proof"). |
| Khó (Nghiên cứu) | **LAB-Bench** | `futurehouse/lab-bench` | Tác vụ nghiên cứu sinh học phân tử (ưu tiên nhánh text: `LitQA`, `ProtocolQA`, `SeqQA`). |

#### D. Y tế / Y khoa (Medicine)
| Độ khó | Dataset | Nguồn / Hugging Face ID | Ghi chú |
| :--- | :--- | :--- | :--- |
| Dễ–Trung bình | **PubMedQA** | `qiaojin/PubMedQA` | Đọc hiểu abstract nghiên cứu y sinh (`yes`/`no`/`maybe`). |
| Trung bình | **MedMCQA** | `openlifescienceai/medmcqa` | Kho lớn đề thi đầu vào y khoa, phù hợp tạo tập train cho router. |
| Trung bình | **MMLU (Medicine)** | `cais/mmlu` (`clinical_knowledge`, `college_medicine`, `medical_genetics`) | Kiến thức y học cơ sở & lâm sàng cơ bản. |
| Trung bình–Khó | **MedQA (USMLE)** | `openlifescienceai/medqa` | Đề thi chứng chỉ hành nghề y khoa Mỹ; chuẩn đánh giá chẩn đoán lâm sàng. |
| Trung bình–Khó | **BioASQ** | `bigbio/bioasq_task_b` | Hỏi đáp y sinh học chuyên sâu. |
| Khó | **MedXpertQA** | `TsinghuaC3I/MedXpertQA` (nhánh `Text`) | Thiết kế thay thế MedQA đã dần bão hòa, lập luận chuyên khoa sâu. |
| Khó (Mở) | **HealthBench** | `openai/healthbench` | Đánh giá hội thoại y tế mở theo rubric bác sĩ. |

#### E. Hóa học & STEM tổng hợp
| Độ khó | Dataset | Nguồn / Hugging Face ID | Ghi chú |
| :--- | :--- | :--- | :--- |
| Trung bình | **MMLU (Chemistry)** | `cais/mmlu` (`high_school_chemistry`, `college_chemistry`) | Kiến thức hóa học phổ thông và đại học. |
| Khó | **ChemBench** | `jablonkagroup/ChemBench` | Đánh giá kiến thức & lập luận hóa học chuyên sâu. |
| Trung bình–Cực khó | **MMLU-Pro** / **SuperGPQA** / **HLE** | `TIGER-Lab/MMLU-Pro`, `m-a-p/SuperGPQA`, `cais/hle` | Phủ đồng thời nhiều ngành STEM từ đại học đến cấp chuyên gia/frontier. |

#### F. Lập trình & Kỹ thuật phần mềm (Coding & SWE)
| Độ khó | Dataset | Nguồn / Hugging Face ID | Ghi chú |
| :--- | :--- | :--- | :--- |
| Dễ | **MBPP** / **HumanEval** | `Muennighoff/mbpp`, `openai/openai_humaneval` | Sinh hàm Python cơ bản (tầng Dễ đẩy về model nhỏ). |
| Trung bình | **BigCodeBench** | `bigcode/bigcodebench` | Tác vụ lập trình thực tế sử dụng >130 thư viện. |
| Khó | **LiveCodeBench** | `PrimeIntellect/LiveCodeBench-v5` | Bài lập trình thi đấu chống data contamination (LeetCode, AtCoder, Codeforces). |
| Khó | **SWE-bench Verified** | `SWE-bench/SWE-bench_Verified` | Sửa lỗi repository thực tế ở mức kỹ thuật phần mềm. |

#### G. Suy luận logic, Tuân thủ chỉ dẫn, Tool Use & Long-Context
| Nhóm năng lực | Dataset | Nguồn / Hugging Face ID | Ghi chú |
| :--- | :--- | :--- | :--- |
| Thường thức (Dễ) | **HellaSwag** / **WinoGrande** | `Rowan/hellaswag`, `allenai/winogrande` | Baseline suy luận thường thức cơ bản. |
| Suy luận (TB–Khó) | **BBH** / **MuSR** | `lukaemon/bbh`, `TAUR-Lab/MuSR` | Thuộc bộ lõi Open LLM Leaderboard v2, lập luận đa bước. |
| Instruction Following | **IFEval** | `google/IFEval` | Kiểm tra tuân thủ ràng buộc định dạng, chấm tự động rule-based, nhạy quantization. |
| Chat mở (Khó) | **Arena-Hard** / **WildBench** | `lmarena-ai/arena-hard-auto`, `allenai/WildBench` | Đại diện prompt hội thoại thực tế phức tạp (chấm bằng LLM-as-a-Judge). |
| Tool Use / Agent | **BFCL** | `gorilla-llm/Berkeley-Function-Calling-Leaderboard` | Đánh giá gọi hàm/JSON schema (Simple → Parallel/Multi-turn), rất nhạy quantization. |
| RAG / Multi-hop | **TriviaQA** / **HotpotQA** | `mandarjoshi/trivia_qa`, `hotpotqa/hotpot_qa` | Truy hồi tri thức & hỏi đáp đa bước. |
| Long-Context | **RULER** / **LongBench v2** | `rbiswasfc/ruler`, `zai-org/LongBench`, `zai-org/LongBench-v2` | Đánh giá ngữ cảnh dài, routing theo độ dài context & kiểm tra nén KV-cache. |

#### H. Luật, Tài chính, Xã hội & Độ trung thực / An toàn
| Nhóm | Dataset | Nguồn / Hugging Face ID | Ghi chú |
| :--- | :--- | :--- | :--- |
| Luật & Tài chính | **LegalBench** / **FinQA** | `nguha/legalbench`, `ibm-research/finqa` | Lập luận pháp lý & phân tích số liệu báo cáo tài chính. |
| Xã hội & Nhân văn | **MMLU-Pro (Phi-STEM)** | `TIGER-Lab/MMLU-Pro` (`law`, `economics`, `business`, `history`, `psychology`, `philosophy`) | Phủ các lĩnh vực ngoài STEM theo khung Dewey của RouterArena. |
| Factuality & Hallucination | **TruthfulQA** / **HaluEval** / **SimpleQA** | `truthfulqa/truthful_qa`, `pminervini/HaluEval`, `basicv8vc/SimpleQA` (hoặc `google/simpleqa-verified`) | Đo mức độ bịa đặt khi chuyển sang model nhỏ hoặc model nén. |
| An toàn (Safety) | **WildGuardMix** | `allenai/wildguardmix` | Đánh giá an toàn nội dung & từ chối yêu cầu độc hại. |

---

### 2. Nhóm Routing Datasets (Train & Benchmark Router)
*Phục vụ: Intelligent Routing — huấn luyện, so sánh baseline và đánh giá công bằng thuật toán điều phối.*

| Vai trò | Dataset | Nguồn / Hugging Face ID | Ghi chú |
| :--- | :--- | :--- | :--- |
| **Chỉ dùng Eval** | **RouterArena** | `RouteWorks/RouterArena` | 8.400 câu, 9 domain (Dewey Decimal), phân tầng theo Bloom's Taxonomy. **Tuyệt đối không dùng để train/calibration.** |
| Train / Baseline | **RouterBench** | `withmartian/routerbench` | Có sẵn ma trận output, độ chính xác và chi phí của nhiều LLM. |
| Train / Baseline | **CARROT / SPROUT** | `CARROT-LLM-Routing/SPROUT` | Dữ liệu routing hiện đại tối ưu đánh đổi chất lượng – chi phí. |
| Train / Baseline | **EmbedLLM** | `RZ412/EmbedLLM` | Hỗ trợ học embedding biểu diễn năng lực từng model. |
| Train / Baseline | **RouteLLM** | `routellm/gpt4_judge_battles`, `routellm/mmlu_battles` | Dữ liệu đối đầu (preference/battles) cho routing model mạnh vs yếu. |
| Benchmark mở rộng | **LLMRouterBench** | GitHub `ynulihao/LLMRouterBench` | >400k mẫu từ 21 dataset trên 33 model, có đánh giá **latency-aware** & cost–accuracy. |
| Dữ liệu quy mô lớn | **RouterEval** | `linggm/RouterEval` | >200 triệu bản ghi đánh giá trên 12 benchmark từ >8.500 LLM. |
| Tham chiếu điểm chuẩn | **Open LLM Leaderboard v2** | `open-llm-leaderboard/results`, `open-llm-leaderboard/requests` | Log sẵn 6 benchmark (`MMLU-Pro`, `GPQA`, `MuSR`, `MATH`, `IFEval`, `BBH`) cho hàng nghìn model gốc & quantized. |

*(Tham khảo thêm phương pháp gán nhãn per-query correctness của bộ `Nine-by-30k` / `Nine-by-300k` trong bài **The Routing Plateau** khi tự tạo nhãn trên đúng pool model của Token Factory.)*

---

### 3. Nhóm Serving Workload, Trace & Quantization Datasets
*Phục vụ: Provider Routing + Performance Benchmark + Performance Prediction + Quantization Degradation.*

| Mục đích | Dataset | Nguồn / Hugging Face ID | Ghi chú |
| :--- | :--- | :--- | :--- |
| Serving Benchmark (vLLM) | **ShareGPT** | `anon8231489123/ShareGPT_Vicuna_unfiltered` hoặc `RyokoAI/ShareGPT52K` | Chuẩn mặc định của `vllm bench serve`, đo TTFT, TPOT, throughput, PagedAttention. |
| Burstiness & Provider Routing | **BurstGPT** | `lzzmm/BurstGPT` | Trace request thực từ Azure OpenAI có tính bùng nổ tải theo thời gian. |
| Multi-turn & Prefix Caching | **LMSYS-Chat-1M** / **WildChat** | `lmsys/lmsys-chat-1m`, `allenai/WildChat-1M` | 1 triệu hội thoại thực tế, test prefix caching & KV-cache pressure. |
| Performance Prediction | **Azure LLM Inference Trace** | `AzureLLMInferenceDataset2023` (dùng trong **Splitwise** & **Vidur**) | Trace production (timestamp, input/output token lengths) dùng làm đầu vào cho simulator/predictive model dự đoán hiệu năng. |
| Quantization Sanity Check | **WikiText-2** | `Salesforce/wikitext` (`wikitext-2-raw-v1`) | Đo nhanh Perplexity (PPL) để phát hiện mô hình nén bị vỡ trọng số. |
| Quantization Sensitive Suite | *(Tổ hợp chọn lọc)* | `IFEval`, `BFCL`, `GSM-HARD`, `MATH-500`, `MMLU-Pro`, `RULER` | Các tập tụt điểm rõ nhất khi nén FP8 / AWQ / GPTQ / INT4 hoặc nén KV-cache. |

---

### 4. Lộ trình tải dữ liệu đề xuất (3 giai đoạn)
1. **Giai đoạn 1 — Core STEM & Routing cơ bản:**
   * Toán (`GSM8K`, `GSM-HARD`, `MATH`, `AIME`) + Vật lý (`MMLU Physics`, `UGPhysics`, `PHYSICS`) + Sinh học (`SciQ`/`MMLU Biology`, `MMLU-Pro Biology`, `GPQA Diamond`) + Y tế (`PubMedQA`/`MedMCQA`, `MedQA`, `MedXpertQA`).
   * Routing: `RouterBench`, `SPROUT` (train/baseline) và `RouterArena` (chỉ hold-out eval).
2. **Giai đoạn 2 — Phủ rộng Production API:**
   * Bổ sung Coding (`HumanEval`, `BigCodeBench`, `LiveCodeBench`), Reasoning & Chat (`BBH`, `IFEval`, `Arena-Hard`), Tool Use (`BFCL`), Long-Context (`RULER`/`LongBench-v2`), Factuality (`SimpleQA`) và Phi-STEM (`MMLU-Pro`, `LegalBench`, `FinQA`).
3. **Giai đoạn 3 — Full Benchmark Engine (Serving & Prediction):**
   * Bổ sung `ShareGPT`, `BurstGPT`, `Azure LLM Inference Trace`, `LMSYS-Chat-1M` (cho vLLM performance benchmark & simulator/predictive model kiểu Vidur) và `WikiText-2` (cho kiểm tra nhanh quantization).

---

 Hugging Face ID | Ghi chú |
| :--- | :--- | :--- | :--- |
| **Chỉ dùng Eval** | **RouterArena** | `RouteWorks/RouterArena` | 8.400 câu, 9 domain (Dewey Decimal), phân tầng theo Bloom's Taxonomy. **Tuyệt đối không dùng để train/calibration.** |
| Train / Baseline | **RouterBench** | `withmartian/routerbench` | Có sẵn ma trận output, độ chính xác và chi phí của nhiều LLM. |
| Train / Baseline | **CARROT / SPROUT** | `CARROT-LLM-Routing/SPROUT` | Dữ liệu routing hiện đại tối ưu đánh đổi chất lượng – chi phí. |
| Train / Baseline | **EmbedLLM** | `RZ412/EmbedLLM` | Hỗ trợ học embedding biểu diễn năng lực từng model. |
| Train / Baseline | **RouteLLM** | `routellm/gpt4_judge_battles`, `routellm/mmlu_battles` | Dữ liệu đối đầu (preference/battles) cho routing model mạnh vs yếu. |
| Benchmark mở rộng | **LLMRouterBench** | GitHub `ynulihao/LLMRouterBench` | >400k mẫu từ 21 dataset trên 33 model, có đánh giá **latency-aware** & cost–accuracy. |
| Dữ liệu quy mô lớn | **RouterEval** | `linggm/RouterEval` | >200 triệu bản ghi đánh giá trên 12 benchmark từ >8.500 LLM. |
| Tham chiếu điểm chuẩn | **Open LLM Leaderboard v2** | `open-llm-leaderboard/results`, `open-llm-leaderboard/requests` | Log sẵn 6 benchmark (`MMLU-Pro`, `GPQA`, `MuSR`, `MATH`, `IFEval`, `BBH`) cho hàng nghìn model gốc & quantized. |

*(Tham khảo thêm phương pháp gán nhãn per-query correctness của bộ `Nine-by-30k` / `Nine-by-300k` trong bài **The Routing Plateau** khi tự tạo nhãn trên đúng pool model của Token Factory.)*

---

### 3. Nhóm Serving Workload, Trace & Quantization Datasets
*Phục vụ: Provider Routing + Performance Benchmark + Performance Prediction + Quantization Degradation.*

| Mục đích | Dataset | Nguồn / Hugging Face ID | Ghi chú |
| :--- | :--- | :--- | :--- |
| Serving Benchmark (vLLM) | **ShareGPT** | `anon8231489123/ShareGPT_Vicuna_unfiltered` hoặc `RyokoAI/ShareGPT52K` | Chuẩn mặc định của `vllm bench serve`, đo TTFT, TPOT, throughput, PagedAttention. |
| Burstiness & Provider Routing | **BurstGPT** | `lzzmm/BurstGPT` | Trace request thực từ Azure OpenAI có tính bùng nổ tải theo thời gian. |
| Multi-turn & Prefix Caching | **LMSYS-Chat-1M** / **WildChat** | `lmsys/lmsys-chat-1m`, `allenai/WildChat-1M` | 1 triệu hội thoại thực tế, test prefix caching & KV-cache pressure. |
| Performance Prediction | **Azure LLM Inference Trace** | `AzureLLMInferenceDataset2023` (dùng trong **Splitwise** & **Vidur**) | Trace production (timestamp, input/output token lengths) dùng làm đầu vào cho simulator/predictive model dự đoán hiệu năng. |
| Quantization Sanity Check | **WikiText-2** | `Salesforce/wikitext` (`wikitext-2-raw-v1`) | Đo nhanh Perplexity (PPL) để phát hiện mô hình nén bị vỡ trọng số. |
| Quantization Sensitive Suite | *(Tổ hợp chọn lọc)* | `IFEval`, `BFCL`, `GSM-HARD`, `MATH-500`, `MMLU-Pro`, `RULER` | Các tập tụt điểm rõ nhất khi nén FP8 / AWQ / GPTQ / INT4 hoặc nén KV-cache. |

---

### 4. Lộ trình tải dữ liệu đề xuất (3 giai đoạn)
1. **Giai đoạn 1 — Core STEM & Routing cơ bản:**
   * Toán (`GSM8K`, `GSM-HARD`, `MATH`, `AIME`) + Vật lý (`MMLU Physics`, `UGPhysics`, `PHYSICS`) + Sinh học (`SciQ`/`MMLU Biology`, `MMLU-Pro Biology`, `GPQA Diamond`) + Y tế (`PubMedQA`/`MedMCQA`, `MedQA`, `MedXpertQA`).
   * Routing: `RouterBench`, `SPROUT` (train/baseline) và `RouterArena` (chỉ hold-out eval).
2. **Giai đoạn 2 — Phủ rộng Production API:**
   * Bổ sung Coding (`HumanEval`, `BigCodeBench`, `LiveCodeBench`), Reasoning & Chat (`BBH`, `IFEval`, `Arena-Hard`), Tool Use (`BFCL`), Long-Context (`RULER`/`LongBench-v2`), Factuality (`SimpleQA`) và Phi-STEM (`MMLU-Pro`, `LegalBench`, `FinQA`).
3. **Giai đoạn 3 — Full Benchmark Engine (Serving & Prediction):**
   * Bổ sung `ShareGPT`, `BurstGPT`, `Azure LLM Inference Trace`, `LMSYS-Chat-1M` (cho vLLM performance benchmark & simulator/predictive model kiểu Vidur) và `WikiText-2` (cho kiểm tra nhanh quantization).
