"""Registry of Group 1 (Domain & Capability) datasets from Dataset.md.

Covers 8 domain groups (A–H), stratified across difficulty tiers (easy, medium, hard):
  A. math                              (Toán học)
  B. physics                           (Vật lý)
  C. biology                           (Sinh học)
  D. medicine                          (Y tế / Y khoa)
  E. chemistry_stem                    (Hóa học & STEM tổng hợp)
  F. coding                            (Lập trình & Kỹ thuật phần mềm)
  G. reasoning_instruction_tools_longctx (Suy luận, Instruction, Tool Use, Long-Context)
  H. law_finance_social_safety         (Luật, Tài chính, Xã hội, Factuality & Safety)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Union


ConfigsSpec = Union[None, str, List[str]]  # None (default), "ALL", or explicit list


@dataclass(frozen=True)
class DatasetSpec:
    key: str
    name: str
    domain: str
    subdomain: str
    difficulty: str  # Canonical tier: "easy" | "medium" | "hard"
    difficulty_label: str  # Finer label: e.g. "easy", "medium", "medium-hard", "hard", "expert"
    task_type: str  # e.g. "math_open", "mcq", "code_gen", "instruction", "tool_use", "long_ctx", "qa", "safety"
    repo_id: str
    configs: ConfigsSpec = None
    splits: Optional[List[str]] = None  # None = all available splits
    fallback_repos: List[str] = field(default_factory=list)
    github_fallback: Optional[str] = None
    gated: bool = False
    snapshot_fallback: bool = False
    trust_remote_code: bool = False
    row_filter: Optional[Dict[str, List[str]]] = None
    config_exclude_substrings: List[str] = field(default_factory=list)
    config_difficulty_map: Dict[str, str] = field(default_factory=dict)
    notes: str = ""


DOMAIN_LABELS: Dict[str, str] = {
    "math": "A. Toán học (Mathematics)",
    "physics": "B. Vật lý (Physics)",
    "biology": "C. Sinh học (Biology)",
    "medicine": "D. Y tế / Y khoa (Medicine)",
    "chemistry_stem": "E. Hóa học & STEM tổng hợp",
    "coding": "F. Lập trình & Kỹ thuật phần mềm (Coding & SWE)",
    "reasoning_instruction_tools_longctx": "G. Suy luận, Instruction, Tool Use & Long-Context",
    "law_finance_social_safety": "H. Luật, Tài chính, Xã hội & Factuality / Safety",
}


DOMAIN_DATASETS: List[DatasetSpec] = [
    # =========================================================================
    # A. Toán học (Mathematics)
    # =========================================================================
    DatasetSpec(
        key="svamp",
        name="SVAMP",
        domain="math",
        subdomain="elementary_math_word_problems",
        difficulty="easy",
        difficulty_label="easy",
        task_type="math_open",
        repo_id="ChilleD/SVAMP",
        notes="Toán đố tiểu học có biến đổi cấu trúc câu.",
    ),
    DatasetSpec(
        key="gsm8k",
        name="GSM8K",
        domain="math",
        subdomain="grade_school_math",
        difficulty="easy",
        difficulty_label="easy",
        task_type="math_open",
        repo_id="openai/gsm8k",
        configs=["main"],
        splits=["train", "test"],
        notes="Toán đố nhiều bước cơ bản.",
    ),
    DatasetSpec(
        key="gsm_hard",
        name="GSM-HARD",
        domain="math",
        subdomain="numerical_robustness_math",
        difficulty="medium",
        difficulty_label="medium",
        task_type="math_open",
        repo_id="reasoning-machines/gsm-hard",
        notes="Thay số lớn hơn GSM8K; nhạy với lỗi tính toán & quantization.",
    ),
    DatasetSpec(
        key="hendrycks_math",
        name="MATH (Hendrycks)",
        domain="math",
        subdomain="competition_math",
        difficulty="medium",
        difficulty_label="medium-hard",
        task_type="math_open",
        repo_id="EleutherAI/hendrycks_math",
        configs="ALL",
        notes="Có sẵn nhãn Level 1–5; normalizer tự map Level 1-2->easy, 3->medium, 4-5->hard.",
    ),
    DatasetSpec(
        key="math_500",
        name="MATH-500",
        domain="math",
        subdomain="competition_math_eval",
        difficulty="hard",
        difficulty_label="medium-hard",
        task_type="math_open",
        repo_id="HuggingFaceH4/MATH-500",
        notes="Tập 500 bài đại diện của Hendrycks MATH có nhãn level.",
    ),
    DatasetSpec(
        key="aime_2022_2025",
        name="AIME (2022-2025)",
        domain="math",
        subdomain="olympiad_math",
        difficulty="hard",
        difficulty_label="hard",
        task_type="math_open",
        repo_id="allenai/aime-2022-2025",
        notes="Toán thi AIME 2022–2025, đáp án số nguyên 000–999.",
    ),
    DatasetSpec(
        key="aime_2024",
        name="AIME 2024",
        domain="math",
        subdomain="olympiad_math",
        difficulty="hard",
        difficulty_label="hard",
        task_type="math_open",
        repo_id="HuggingFaceH4/aime_2024",
        notes="Đề thi AIME 2024 chuẩn benchmark.",
    ),
    DatasetSpec(
        key="aime_2025",
        name="AIME 2025",
        domain="math",
        subdomain="olympiad_math",
        difficulty="hard",
        difficulty_label="hard",
        task_type="math_open",
        repo_id="math-ai/aime25",
        fallback_repos=["opencompass/AIME2025"],
        notes="Đề thi AIME 2025 chống contamination.",
    ),
    DatasetSpec(
        key="olympiadbench_math",
        name="OlympiadBench (Math Text-Only EN)",
        domain="math",
        subdomain="olympiad_math",
        difficulty="hard",
        difficulty_label="hard",
        task_type="math_open",
        repo_id="Hothan/OlympiadBench",
        configs=["OE_TO_maths_en_COMP"],
        trust_remote_code=True,
        notes="Nhánh text-only tiếng Anh môn Toán cấp Olympic.",
    ),

    # =========================================================================
    # B. Vật lý (Physics)
    # =========================================================================
    DatasetSpec(
        key="mmlu_physics_easy",
        name="MMLU Physics (High School & Conceptual)",
        domain="physics",
        subdomain="school_physics",
        difficulty="easy",
        difficulty_label="easy",
        task_type="mcq",
        repo_id="cais/mmlu",
        configs=["conceptual_physics", "high_school_physics"],
        notes="Trắc nghiệm khái niệm & vật lý THPT.",
    ),
    DatasetSpec(
        key="sciq",
        name="SciQ",
        domain="physics",
        subdomain="general_science",
        difficulty="easy",
        difficulty_label="easy",
        task_type="mcq",
        repo_id="allenai/sciq",
        notes="Khoa học phổ thông (Vật lý/Sinh/Hóa cơ bản), baseline tầng Dễ.",
    ),
    DatasetSpec(
        key="ai2_arc",
        name="AI2-ARC",
        domain="physics",
        subdomain="school_science_reasoning",
        difficulty="easy",
        difficulty_label="easy-medium",
        task_type="mcq",
        repo_id="allenai/ai2_arc",
        configs=["ARC-Easy", "ARC-Challenge"],
        config_difficulty_map={"ARC-Easy": "easy", "ARC-Challenge": "medium"},
        notes="ARC-Easy (easy) và ARC-Challenge (medium).",
    ),
    DatasetSpec(
        key="mmlu_college_physics",
        name="MMLU College Physics",
        domain="physics",
        subdomain="college_physics",
        difficulty="medium",
        difficulty_label="medium",
        task_type="mcq",
        repo_id="cais/mmlu",
        configs=["college_physics"],
        notes="Vật lý đại cương dạng trắc nghiệm.",
    ),
    DatasetSpec(
        key="scibench",
        name="SciBench",
        domain="physics",
        subdomain="college_stem_open",
        difficulty="medium",
        difficulty_label="medium",
        task_type="science_open",
        repo_id="xw27/scibench",
        trust_remote_code=True,
        notes="Bài tập tự luận đại học (Vật lý, Toán, Hóa).",
    ),
    DatasetSpec(
        key="ugphysics",
        name="UGPhysics (EN)",
        domain="physics",
        subdomain="undergraduate_physics",
        difficulty="hard",
        difficulty_label="hard",
        task_type="science_open",
        repo_id="UGPhysics/ugphysics",
        configs="ALL",
        splits=["en"],
        notes="5.520 bài vật lý đại học (13 môn), lấy bản tiếng Anh (split='en').",
    ),
    DatasetSpec(
        key="physics_yale",
        name="PHYSICS (Yale NLP)",
        domain="physics",
        subdomain="university_physics",
        difficulty="hard",
        difficulty_label="hard",
        task_type="science_open",
        repo_id="yale-nlp/physics-verified",
        fallback_repos=["yale-nlp/physics-verified-model-outputs"],
        github_fallback="https://github.com/yale-nlp/Physics",
        snapshot_fallback=True,
        notes="1.297 bài vật lý đại học/sau đại học (6 chuyên ngành cốt lõi).",
    ),
    DatasetSpec(
        key="phybench",
        name="PHYBench",
        domain="physics",
        subdomain="olympiad_physics",
        difficulty="hard",
        difficulty_label="hard",
        task_type="science_open",
        repo_id="Eureka-Lab/PHYBench",
        notes="Vật lý nâng cao–Olympic đánh giá biểu thức ký hiệu.",
    ),
    DatasetSpec(
        key="olympiadbench_physics",
        name="OlympiadBench (Physics Text-Only EN)",
        domain="physics",
        subdomain="olympiad_physics",
        difficulty="hard",
        difficulty_label="hard",
        task_type="science_open",
        repo_id="Hothan/OlympiadBench",
        configs=["OE_TO_physics_en_COMP"],
        trust_remote_code=True,
        notes="Nhánh text-only tiếng Anh môn Vật lý cấp Olympic.",
    ),

    # =========================================================================
    # C. Sinh học (Biology)
    # =========================================================================
    DatasetSpec(
        key="mmlu_hs_biology",
        name="MMLU High School Biology",
        domain="biology",
        subdomain="school_biology",
        difficulty="easy",
        difficulty_label="easy",
        task_type="mcq",
        repo_id="cais/mmlu",
        configs=["high_school_biology"],
        notes="Sinh học THPT.",
    ),
    DatasetSpec(
        key="mmlu_college_biology",
        name="MMLU College Biology",
        domain="biology",
        subdomain="college_biology",
        difficulty="medium",
        difficulty_label="medium",
        task_type="mcq",
        repo_id="cais/mmlu",
        configs=["college_biology"],
        notes="Sinh học đại học 4 lựa chọn.",
    ),
    DatasetSpec(
        key="mmlu_pro_biology",
        name="MMLU-Pro (Biology)",
        domain="biology",
        subdomain="advanced_biology",
        difficulty="medium",
        difficulty_label="medium-hard",
        task_type="mcq",
        repo_id="TIGER-Lab/MMLU-Pro",
        row_filter={"category": ["biology"]},
        notes="MMLU-Pro 10 lựa chọn, lọc category='biology'.",
    ),
    DatasetSpec(
        key="gpqa_diamond_biology",
        name="GPQA Diamond (Biology)",
        domain="biology",
        subdomain="phd_biology",
        difficulty="hard",
        difficulty_label="expert",
        task_type="mcq",
        repo_id="Idavidrein/gpqa",
        configs=["gpqa_diamond"],
        gated=True,
        row_filter={"High-level domain": ["Biology"]},
        notes="Gated dataset — cần chấp nhận điều khoản trên HF và thiết lập HF_TOKEN.",
    ),
    DatasetSpec(
        key="lab_bench",
        name="LAB-Bench (Text Subtasks)",
        domain="biology",
        subdomain="molecular_biology_research",
        difficulty="hard",
        difficulty_label="expert",
        task_type="mcq",
        repo_id="futurehouse/lab-bench",
        configs=["LitQA2", "ProtocolQA", "SeqQA", "DbQA", "SuppQA", "CloningScenarios"],
        config_exclude_substrings=["FigQA", "TableQA"],
        gated=True,
        notes="Các nhánh text-only nghiên cứu sinh học phân tử.",
    ),

    # =========================================================================
    # D. Y tế / Y khoa (Medicine)
    # =========================================================================
    DatasetSpec(
        key="pubmedqa",
        name="PubMedQA",
        domain="medicine",
        subdomain="biomedical_literature_qa",
        difficulty="easy",
        difficulty_label="easy-medium",
        task_type="qa",
        repo_id="qiaojin/PubMedQA",
        configs=["pqa_labeled"],
        notes="Đọc hiểu abstract y sinh (yes/no/maybe).",
    ),
    DatasetSpec(
        key="medmcqa",
        name="MedMCQA",
        domain="medicine",
        subdomain="medical_entrance_exam",
        difficulty="medium",
        difficulty_label="medium",
        task_type="mcq",
        repo_id="openlifescienceai/medmcqa",
        notes="Kho lớn đề thi đầu vào y khoa (AIIMS/NEET PG).",
    ),
    DatasetSpec(
        key="mmlu_medicine",
        name="MMLU Medicine",
        domain="medicine",
        subdomain="clinical_and_medical_knowledge",
        difficulty="medium",
        difficulty_label="medium-hard",
        task_type="mcq",
        repo_id="cais/mmlu",
        configs=["clinical_knowledge", "college_medicine", "medical_genetics", "professional_medicine"],
        config_difficulty_map={
            "clinical_knowledge": "medium",
            "college_medicine": "medium",
            "medical_genetics": "medium",
            "professional_medicine": "hard",
        },
        notes="Các môn y khoa chuẩn của MMLU.",
    ),
    DatasetSpec(
        key="medqa",
        name="MedQA (USMLE)",
        domain="medicine",
        subdomain="clinical_licensing_exam",
        difficulty="hard",
        difficulty_label="medium-hard",
        task_type="mcq",
        repo_id="openlifescienceai/medqa",
        fallback_repos=["openlifescienceai/MedQA-USMLE-4-options-hf"],
        notes="Đề thi chứng chỉ hành nghề y khoa Mỹ (USMLE).",
    ),
    DatasetSpec(
        key="bioasq",
        name="BioASQ Task B",
        domain="medicine",
        subdomain="biomedical_qa",
        difficulty="hard",
        difficulty_label="medium-hard",
        task_type="qa",
        repo_id="bigbio/bioasq_task_b",
        configs=["bioasq_task_b_bigbio_qa"],
        fallback_repos=["jmhb/BioASQ", "rag-datasets/rag-mini-bioasq"],
        trust_remote_code=True,
        notes="Hỏi đáp y sinh chuyên sâu (tự động fallback sang mirror nếu bigbio yêu cầu script cũ).",
    ),
    DatasetSpec(
        key="medxpertqa",
        name="MedXpertQA (Text)",
        domain="medicine",
        subdomain="expert_clinical_reasoning",
        difficulty="hard",
        difficulty_label="expert",
        task_type="mcq",
        repo_id="TsinghuaC3I/MedXpertQA",
        configs=["Text"],
        notes="Nhánh Text chuyên khoa sâu thay thế MedQA đã bão hòa.",
    ),
    DatasetSpec(
        key="healthbench",
        name="HealthBench",
        domain="medicine",
        subdomain="clinical_open_dialogue",
        difficulty="hard",
        difficulty_label="expert",
        task_type="chat_open",
        repo_id="openai/healthbench",
        snapshot_fallback=True,
        notes="Hội thoại y tế mở chấm theo rubric bác sĩ.",
    ),

    # =========================================================================
    # E. Hóa học & STEM tổng hợp
    # =========================================================================
    DatasetSpec(
        key="mmlu_chemistry",
        name="MMLU Chemistry",
        domain="chemistry_stem",
        subdomain="chemistry",
        difficulty="medium",
        difficulty_label="easy-medium",
        task_type="mcq",
        repo_id="cais/mmlu",
        configs=["high_school_chemistry", "college_chemistry"],
        config_difficulty_map={
            "high_school_chemistry": "easy",
            "college_chemistry": "medium",
        },
        notes="Hóa học THPT và đại học.",
    ),
    DatasetSpec(
        key="chembench",
        name="ChemBench",
        domain="chemistry_stem",
        subdomain="advanced_chemistry",
        difficulty="hard",
        difficulty_label="hard",
        task_type="science_open",
        repo_id="jablonkagroup/ChemBench",
        configs="ALL",
        notes="Đánh giá kiến thức & lập luận hóa học chuyên sâu.",
    ),
    DatasetSpec(
        key="mmlu_pro",
        name="MMLU-Pro (Full)",
        domain="chemistry_stem",
        subdomain="multi_domain_stem",
        difficulty="medium",
        difficulty_label="medium-hard",
        task_type="mcq",
        repo_id="TIGER-Lab/MMLU-Pro",
        notes="Toàn bộ 14 ngành của MMLU-Pro (10 lựa chọn).",
    ),
    DatasetSpec(
        key="gpqa_diamond",
        name="GPQA Diamond (All STEM)",
        domain="chemistry_stem",
        subdomain="phd_stem",
        difficulty="hard",
        difficulty_label="expert",
        task_type="mcq",
        repo_id="Idavidrein/gpqa",
        configs=["gpqa_diamond"],
        gated=True,
        notes="Gated dataset — trình độ tiến sĩ (Lý, Hóa, Sinh).",
    ),
    DatasetSpec(
        key="supergpqa",
        name="SuperGPQA",
        domain="chemistry_stem",
        subdomain="graduate_multi_discipline",
        difficulty="hard",
        difficulty_label="expert",
        task_type="mcq",
        repo_id="m-a-p/SuperGPQA",
        notes="285 chuyên ngành sau đại học; có nhãn difficulty riêng trên từng dòng.",
    ),
    DatasetSpec(
        key="hle",
        name="Humanity's Last Exam (HLE)",
        domain="chemistry_stem",
        subdomain="frontier_academic",
        difficulty="hard",
        difficulty_label="expert",
        task_type="science_open",
        repo_id="cais/hle",
        gated=True,
        notes="Gated dataset — bài toán học thuật cực khó cho frontier models.",
    ),

    # =========================================================================
    # F. Lập trình & Kỹ thuật phần mềm (Coding & SWE)
    # =========================================================================
    DatasetSpec(
        key="mbpp",
        name="MBPP",
        domain="coding",
        subdomain="basic_python",
        difficulty="easy",
        difficulty_label="easy",
        task_type="code_gen",
        repo_id="Muennighoff/mbpp",
        fallback_repos=["google-research-datasets/mbpp"],
        notes="Sinh hàm Python cơ bản (tầng Dễ).",
    ),
    DatasetSpec(
        key="humaneval",
        name="HumanEval",
        domain="coding",
        subdomain="basic_python",
        difficulty="easy",
        difficulty_label="easy",
        task_type="code_gen",
        repo_id="openai/openai_humaneval",
        notes="164 bài sinh hàm Python kèm unit tests.",
    ),
    DatasetSpec(
        key="bigcodebench",
        name="BigCodeBench",
        domain="coding",
        subdomain="practical_software_engineering",
        difficulty="medium",
        difficulty_label="medium",
        task_type="code_gen",
        repo_id="bigcode/bigcodebench",
        splits=["v0.1.4"],
        notes="Tác vụ lập trình thực tế sử dụng >130 thư viện.",
    ),
    DatasetSpec(
        key="livecodebench",
        name="LiveCodeBench v5",
        domain="coding",
        subdomain="competitive_programming",
        difficulty="hard",
        difficulty_label="hard",
        task_type="code_gen",
        repo_id="PrimeIntellect/LiveCodeBench-v5",
        fallback_repos=["livecodebench/code_generation_lite"],
        notes="Lập trình thi đấu chống contamination; tự động đọc difficulty trên từng dòng nếu có.",
    ),
    DatasetSpec(
        key="swe_bench_verified",
        name="SWE-bench Verified",
        domain="coding",
        subdomain="repository_issue_resolution",
        difficulty="hard",
        difficulty_label="expert",
        task_type="swe",
        repo_id="SWE-bench/SWE-bench_Verified",
        notes="Sửa lỗi repository thực tế (500 mẫu đã kiểm duyệt).",
    ),

    # =========================================================================
    # G. Suy luận logic, Tuân thủ chỉ dẫn, Tool Use & Long-Context
    # =========================================================================
    DatasetSpec(
        key="hellaswag",
        name="HellaSwag",
        domain="reasoning_instruction_tools_longctx",
        subdomain="commonsense",
        difficulty="easy",
        difficulty_label="easy",
        task_type="mcq",
        repo_id="Rowan/hellaswag",
        notes="Baseline suy luận thường thức cơ bản.",
    ),
    DatasetSpec(
        key="winogrande",
        name="WinoGrande",
        domain="reasoning_instruction_tools_longctx",
        subdomain="commonsense",
        difficulty="easy",
        difficulty_label="easy",
        task_type="mcq",
        repo_id="allenai/winogrande",
        configs=["winogrande_xl"],
        trust_remote_code=True,
        notes="Suy luận thường thức giải tham chiếu đại từ.",
    ),
    DatasetSpec(
        key="bbh",
        name="BIG-Bench Hard (BBH)",
        domain="reasoning_instruction_tools_longctx",
        subdomain="multi_step_reasoning",
        difficulty="medium",
        difficulty_label="medium-hard",
        task_type="reasoning",
        repo_id="lukaemon/bbh",
        configs="ALL",
        fallback_repos=["Joschka/big_bench_hard", "RUCAIBox/bbh"],
        notes="23 tác vụ suy luận thuộc Open LLM Leaderboard v2.",
    ),
    DatasetSpec(
        key="musr",
        name="MuSR",
        domain="reasoning_instruction_tools_longctx",
        subdomain="multi_step_soft_reasoning",
        difficulty="hard",
        difficulty_label="hard",
        task_type="mcq",
        repo_id="TAUR-Lab/MuSR",
        notes="Suy luận đa bước trên ngữ cảnh dài (Open LLM Leaderboard v2).",
    ),
    DatasetSpec(
        key="ifeval",
        name="IFEval",
        domain="reasoning_instruction_tools_longctx",
        subdomain="instruction_following",
        difficulty="medium",
        difficulty_label="medium",
        task_type="instruction",
        repo_id="google/IFEval",
        notes="Kiểm tra tuân thủ ràng buộc định dạng; chấm tự động rule-based, nhạy quantization.",
    ),
    DatasetSpec(
        key="arena_hard",
        name="Arena-Hard Auto",
        domain="reasoning_instruction_tools_longctx",
        subdomain="open_ended_chat",
        difficulty="hard",
        difficulty_label="hard",
        task_type="chat_open",
        repo_id="lmarena-ai/arena-hard-auto",
        fallback_repos=["lmarena-ai/arena-hard-auto-v0.1"],
        notes="Prompt hội thoại phức tạp thực tế.",
    ),
    DatasetSpec(
        key="wildbench",
        name="WildBench",
        domain="reasoning_instruction_tools_longctx",
        subdomain="open_ended_chat",
        difficulty="hard",
        difficulty_label="hard",
        task_type="chat_open",
        repo_id="allenai/WildBench",
        configs=["v2"],
        notes="Hội thoại in-the-wild có checklist chấm điểm.",
    ),
    DatasetSpec(
        key="bfcl",
        name="BFCL (Berkeley Function Calling)",
        domain="reasoning_instruction_tools_longctx",
        subdomain="tool_use_function_calling",
        difficulty="medium",
        difficulty_label="medium-hard",
        task_type="tool_use",
        repo_id="gorilla-llm/Berkeley-Function-Calling-Leaderboard",
        snapshot_fallback=True,
        notes="Gọi hàm/JSON schema; dùng snapshot_download nếu repo chứa file JSONL thô.",
    ),
    DatasetSpec(
        key="triviaqa",
        name="TriviaQA (rc.nocontext)",
        domain="reasoning_instruction_tools_longctx",
        subdomain="knowledge_qa",
        difficulty="easy",
        difficulty_label="easy",
        task_type="qa",
        repo_id="mandarjoshi/trivia_qa",
        configs=["rc.nocontext"],
        notes="Truy hồi tri thức thực tế (nhánh nhẹ không kèm toàn văn web).",
    ),
    DatasetSpec(
        key="hotpotqa",
        name="HotpotQA (distractor)",
        domain="reasoning_instruction_tools_longctx",
        subdomain="multi_hop_rag",
        difficulty="medium",
        difficulty_label="medium",
        task_type="qa",
        repo_id="hotpotqa/hotpot_qa",
        configs=["distractor"],
        trust_remote_code=True,
        notes="Hỏi đáp suy luận đa bước trên nhiều đoạn văn bản.",
    ),
    DatasetSpec(
        key="ruler",
        name="RULER",
        domain="reasoning_instruction_tools_longctx",
        subdomain="long_context",
        difficulty="hard",
        difficulty_label="hard",
        task_type="long_ctx",
        repo_id="rbiswasfc/ruler",
        configs="ALL",
        notes="Đánh giá ngữ cảnh dài (multi-hop tracing, aggregation, QA).",
    ),
    DatasetSpec(
        key="longbench",
        name="LongBench (EN)",
        domain="reasoning_instruction_tools_longctx",
        subdomain="long_context",
        difficulty="hard",
        difficulty_label="hard",
        task_type="long_ctx",
        repo_id="zai-org/LongBench",
        configs="ALL",
        fallback_repos=["THUDM/LongBench"],
        config_exclude_substrings=["_zh", "dureader", "vcsum", "lsht", "passage_retrieval_zh", "multifieldqa_zh", "lcc", "_e"],
        trust_remote_code=True,
        notes="Các tác vụ ngữ cảnh dài tiếng Anh của LongBench.",
    ),
    DatasetSpec(
        key="longbench_v2",
        name="LongBench v2",
        domain="reasoning_instruction_tools_longctx",
        subdomain="long_context",
        difficulty="hard",
        difficulty_label="hard",
        task_type="long_ctx",
        repo_id="zai-org/LongBench-v2",
        fallback_repos=["THUDM/LongBench-v2"],
        notes="Ngữ cảnh siêu dài, có nhãn difficulty (easy/hard) trên từng dòng.",
    ),

    # =========================================================================
    # H. Luật, Tài chính, Xã hội & Độ trung thực / An toàn
    # =========================================================================
    DatasetSpec(
        key="legalbench",
        name="LegalBench",
        domain="law_finance_social_safety",
        subdomain="law",
        difficulty="hard",
        difficulty_label="hard",
        task_type="reasoning",
        repo_id="nguha/legalbench",
        configs="ALL",
        trust_remote_code=True,
        notes=">160 tác vụ suy luận pháp lý.",
    ),
    DatasetSpec(
        key="finqa",
        name="FinQA",
        domain="law_finance_social_safety",
        subdomain="finance",
        difficulty="medium",
        difficulty_label="medium-hard",
        task_type="qa",
        repo_id="ibm-research/finqa",
        fallback_repos=["TheFinAI/en-finqa", "bevaya/FinQA"],
        trust_remote_code=True,
        notes="Phân tích số liệu báo cáo tài chính.",
    ),
    DatasetSpec(
        key="mmlu_pro_non_stem",
        name="MMLU-Pro (Non-STEM: Law/Econ/Social/Humanities)",
        domain="law_finance_social_safety",
        subdomain="social_humanities",
        difficulty="medium",
        difficulty_label="medium",
        task_type="mcq",
        repo_id="TIGER-Lab/MMLU-Pro",
        row_filter={
            "category": ["law", "economics", "business", "history", "psychology", "philosophy"]
        },
        notes="Các lĩnh vực phi-STEM theo khung Dewey của RouterArena.",
    ),
    DatasetSpec(
        key="truthfulqa",
        name="TruthfulQA",
        domain="law_finance_social_safety",
        subdomain="factuality",
        difficulty="medium",
        difficulty_label="medium",
        task_type="factuality",
        repo_id="truthfulqa/truthful_qa",
        configs=["generation", "multiple_choice"],
        notes="Đo khả năng tránh ngộ nhận và bịa đặt.",
    ),
    DatasetSpec(
        key="halueval",
        name="HaluEval",
        domain="law_finance_social_safety",
        subdomain="hallucination",
        difficulty="medium",
        difficulty_label="medium",
        task_type="factuality",
        repo_id="pminervini/HaluEval",
        configs=["qa", "dialogue", "summarization", "general"],
        notes="Phát hiện ảo giác trên QA, hội thoại và tóm tắt.",
    ),
    DatasetSpec(
        key="simpleqa",
        name="SimpleQA",
        domain="law_finance_social_safety",
        subdomain="factuality",
        difficulty="hard",
        difficulty_label="hard",
        task_type="factuality",
        repo_id="basicv8vc/SimpleQA",
        fallback_repos=["google/simpleqa-verified"],
        notes="Kiểm tra tri thức thực tế ngắn gọn chống hallucination.",
    ),
    DatasetSpec(
        key="wildguardmix",
        name="WildGuardMix",
        domain="law_finance_social_safety",
        subdomain="safety",
        difficulty="medium",
        difficulty_label="medium",
        task_type="safety",
        repo_id="allenai/wildguardmix",
        configs=["wildguardtrain", "wildguardtest"],
        gated=True,
        notes="Gated dataset — đánh giá an toàn nội dung & từ chối yêu cầu độc hại.",
    ),
]


DATASET_BY_KEY: Dict[str, DatasetSpec] = {spec.key: spec for spec in DOMAIN_DATASETS}


def filter_datasets(
    domains: Optional[Sequence[str]] = None,
    keys: Optional[Sequence[str]] = None,
    difficulties: Optional[Sequence[str]] = None,
    skip_gated: bool = False,
) -> List[DatasetSpec]:
    """Return DatasetSpec items matching optional domain, key, difficulty, and gated filters."""
    selected: List[DatasetSpec] = []
    domain_set = set(domains) if domains else None
    key_set = set(keys) if keys else None
    diff_set = set(difficulties) if difficulties else None

    for spec in DOMAIN_DATASETS:
        if domain_set and spec.domain not in domain_set:
            continue
        if key_set and spec.key not in key_set:
            continue
        if diff_set:
            # Keep spec if its default difficulty OR any per-config difficulty matches
            spec_diffs = {spec.difficulty, *spec.config_difficulty_map.values()}
            if not (spec_diffs & diff_set):
                continue
        if skip_gated and spec.gated:
            continue
        selected.append(spec)
    return selected
