# 머신비전 AX 보조 레퍼런스

검수일: 2026-11-16

이 문서는 기존 머신비전 경험에 AX 기능을 연결할 때 참고하는 보조 자료다. 현재 목표인 일반 기업 AX Agent 포트폴리오의 주 자료는 아니다.

후보 저장소를 내려받아 실제 코드, 데이터 처리, 평가 산출물, 화면 구성을 확인했다. 대부분 2026년에 공개된 최근 포트폴리오이고 일부는 단일 커밋이므로, 장기간 운영된 프로젝트로 보기는 어렵다. 여기서 A 등급은 학습 흐름과 구현 내용이 좋다는 뜻이다.

## 먼저 볼 5개

### 1. 데이터부터 머신비전 기능까지: Industrial Visual Anomaly Detection

- GitHub: <https://github.com/umerharoon890/industrial-visual-anomaly-detection>
- 추천 등급: A
- 데이터: MVTec AD 15개 카테고리
- 흐름: 환경 설정 → 데이터 탐색 → Autoencoder 기준선 → ResNet-18 patch memory → few-shot 결함 분류 → 강건성 실험 → CLI·Streamlit
- 평가: image ROC-AUC, AP, Recall, F1, pixel localization, 밝기·대비·노이즈·블러·회전 실험

가장 먼저 볼 저장소다. 노트북이 실제 학습 순서대로 나뉘어 있어서, 데이터 폴더를 어떻게 만들고 어떤 기준선을 세운 뒤 모델을 개선하는지 따라갈 수 있다.

먼저 볼 파일:

1. `notebooks/02_dataset_exploration.ipynb`
2. `notebooks/03_autoencoder_baseline.ipynb`
3. `notebooks/04_feature_based_anomaly_detection.ipynb`
4. `notebooks/06_multicategory_and_robustness.ipynb`
5. `app/streamlit_app.py`

한계: 실제 생산라인 카메라 편차와 작업자 검수 저장 기능은 없다. Git 이력도 단일 커밋이다.

### 2. 실제 검수 업무 화면: Open AOI

- GitHub: <https://github.com/Aman9y/open-aoi>
- 추천 등급: A
- 데이터: PCB·박스 합성 데이터 생성기, manifest, 라벨, 참조 이미지
- 흐름: 보드 탐지 → 정렬 → ROI 검사 → SSIM·difference 판정 → `GOOD / DEFECTIVE / REVIEW` → 검사 이력·통계
- 제품 형태: React, FastAPI, 업로드·웹캠·스트림 입력, Analytics 화면

이 저장소에서 볼 것은 모델보다 업무 흐름이다. 정렬 실패, 저화질, 낮은 신뢰도 결과를 `REVIEW`로 보내고 사람이 확인하게 만든다. AX에서 자동화 범위를 어디까지 두고 어떤 경우에 사람에게 넘기는지 이해하기 좋다.

확인할 부분:

1. 합성 데이터 생성과 manifest 구조
2. 이미지 정렬 실패 처리
3. `REVIEW` 판정 조건
4. annotated image와 결함 카드
5. 검사 이력과 Analytics 화면

한계: 기본 판정은 학습형 이상탐지보다 규칙 기반 영상 비교에 가깝고, 실제 설비 데이터 검증은 없다. 이 저장소도 단일 커밋이다.

### 3. 데이터셋과 평가셋을 만드는 법: Hiver AI Support Agent

- GitHub: <https://github.com/sowmya-sagili/Hiver-AI-Support-Agent>
- 추천 등급: A
- 원본 데이터: Kaggle Customer Support on Twitter 281만 건 중 `@AppleSupport` 대화
- 데이터 구성: 약한 감독 학습 1,500건, 검색 코퍼스 2,504건, 사람이 검수한 golden set 196건
- 흐름: 대화 복원 → 브랜드 필터 → 9개 intent taxonomy → 기준선 → 유사 사례 검색 → 답변 → 자동 처리·상담원 이관
- 평가: Macro F1, retrieval match, escalation precision·recall·F1, 답변 rubric, 실패 분석, 데이터 누수 테스트

VOC를 주제로 정하지 않더라도 꼭 봐야 한다. 실무형 AI 프로젝트에서 가장 어려운 부분은 모델 호출보다 데이터 출처, 라벨 기준, 평가셋 분리다. 이 저장소는 학습 데이터와 검색 데이터에 golden set 대화가 섞이지 않도록 테스트까지 둔다.

먼저 확인할 부분:

1. raw 대화를 conversation 단위로 복원하는 코드
2. intent taxonomy와 라벨 기준
3. golden set 검수용 Streamlit UI
4. 학습·검색·평가 데이터 누수 검사
5. 실패 사례와 production-ready가 아니라고 판단한 근거

한계: 외부 LLM 없이 재현하기 위한 template fallback이 들어 있다. 전체 저장소가 단일 커밋이다.

### 4. 내 경력과 가장 가까운 완성형: AI Visual Inspector

- GitHub: <https://github.com/AliAbdien/AI-Visual-Inspector>
- 추천 등급: B
- 데이터: MVTec AD의 bottle, cable, metal_nut, screw
- 흐름: PatchCore·EfficientAD → 이상 점수·heatmap → Qwen2.5-VL 결함 설명 → FastAPI → Streamlit
- 실행 방식: 이상탐지는 로컬 PyTorch, 설명 모델은 Ollama의 로컬 VLM

사용자의 기존 머신비전 경험에 AX를 붙인 형태와 가장 비슷하다. 중요한 설계는 VLM이 합격·불합격을 결정하지 않는다는 점이다. 결정은 이상탐지 모델이 하고, VLM은 결함 유형·원인·심각도를 설명한다. 둘이 충돌하면 VLM 설명을 버린다.

먼저 확인할 부분:

1. `training/`의 PatchCore·EfficientAD 비교
2. `backend/detector.py`의 판정 로직
3. `backend/vlm_explainer.py`의 로컬 VLM 호출
4. 판정 충돌 guardrail
5. FastAPI 응답을 Streamlit에 연결하는 방식

한계: 과거 불량 사례나 작업 표준서를 검색하는 RAG는 없다. 테스트와 실제 평가 파일도 상위 세 저장소보다 적다.

### 5. 포트폴리오를 어떻게 보여주는가: Visual QC Project

- 프로젝트 글: <https://senanur-cetin.vercel.app/projects/visual-qc-project>
- GitHub: <https://github.com/senanurcetin/visual-qc-project>
- 추천 등급: A
- 데이터: NEU-CLS 철강 표면 이미지 1,800장, 6개 클래스
- 흐름: EDA·특징 추출 → 모델 비교 → 클래스별 오류 분석 → 불확실성 기반 검수 큐 → RAG → 작업자 화면
- 평가: Macro F1, 강건성, 상위 20% 검수 큐의 오류 포착률, retrieval benchmark, 답변 grounding 평가

코드뿐 아니라 포트폴리오 표현을 보기 좋은 사례다. 문제, 데이터, 평가, 사람이 쓰는 화면, 한계를 한 페이지에 연결한다. 실공장 연결이 아니라 시뮬레이션이라는 점과 모델 점수가 생산 준비 완료를 뜻하지 않는다는 점도 명시한다.

## 다음에 볼 3개

### 6. 제조 데이터의 사업 문제 정의: Flying-Probe Copilot

- 사례 글: <https://github.com/Hrushiekesh-Reddy/flying-probe-copilot/blob/main/docs/case-study.md>
- GitHub: <https://github.com/Hrushiekesh-Reddy/flying-probe-copilot>
- 추천 등급: A

PCBA 테스트 로그를 생성하고 DuckDB에 적재한 뒤 yield, Pareto, SPC, anomaly 분석과 RAG 질의를 붙인다. 실제 고객 로그를 공개할 수 없어 합성 데이터 생성기부터 만든 이유, 8주 범위 결정, 제외한 기능, 평가 기준까지 적혀 있다. “어떤 팀의 어떤 문제를 왜 자동화했는가”를 쓰는 방식은 이 사례를 참고하면 된다.

### 7. API 모델과 로컬 모델을 비교한 사례: Smart Factory Anomaly Reporting

- GitHub: <https://github.com/GH-Door/multiModal_anomaly_report>
- 추천 등급: A

Anomalib, heatmap 구조화, 지식 RAG, DINOv2 visual RAG, PostgreSQL, FastAPI, React를 연결한다. Gemini 같은 API 모델과 Gemma·Qwen·InternVL 같은 로컬 모델의 정확도와 지연시간을 같은 평가셋에서 비교한다. 첫 구현용으로는 크지만, 나중에 API와 로컬 모델을 선택할 때 참고할 수 있다.

### 8. VOC 결과를 제품으로 만드는 법: ReviewLens

- GitHub: <https://github.com/Arlikhozhaev/ReviewLens>
- 추천 등급: B

CSV 리뷰를 받아 embedding, k-means clustering, LLM 요약을 거쳐 대시보드와 PDF·CSV 보고서로 만든다. Next.js, Supabase, Vercel, 공유 링크, 비밀번호, 만료 설정까지 구현되어 있다. 데이터와 모델 평가는 약하므로 제품 화면과 결과 공유 방식만 참고한다.

## 읽는 순서

1. `industrial-visual-anomaly-detection`에서 데이터와 모델 학습 순서를 본다.
2. `open-aoi`에서 `REVIEW` 큐와 작업자 화면을 본다.
3. `Hiver-AI-Support-Agent`에서 golden set과 데이터 누수 방지 방식을 본다.
4. `AI-Visual-Inspector`에서 로컬 이상탐지와 로컬 VLM 연결을 본다.
5. `Visual QC Project`에서 GitHub 결과를 포트폴리오 글로 옮기는 방식을 본다.

## 이 자료들에서 가져올 프로젝트 구조

사용자에게 맞는 1차 주제는 `Vision Quality AX Workbench`다.

```text
검사 이미지 수집
  → 데이터 검증·분할
  → 정상 이미지 중심 이상탐지 기준선
  → 임계값과 평가셋 고정
  → GOOD / DEFECTIVE / REVIEW
  → 사람이 REVIEW 결과를 확정
  → VLM이 검사 리포트 초안 작성
  → 과거 불량 사례·SOP를 RAG로 검색
  → 검사 이력·오류·처리시간 대시보드
```

처음부터 대시보드를 만드는 순서가 아니다. 데이터 구조와 평가셋을 먼저 고정하고, 판정 기능을 만든 다음, 사람이 검수하는 화면을 붙인다. API와 로컬 모델 비교는 같은 golden set에서 품질·지연시간·비용을 측정할 수 있게 된 뒤 진행한다.

## 지금 볼 범위

오늘은 첫 번째 저장소의 README와 `02_dataset_exploration.ipynb`까지만 본다. 코드를 실행하거나 전부 이해할 필요는 없다. 아래 네 가지만 메모한다.

1. 원본 데이터가 어디에서 오는가
2. 정상·불량·마스크 폴더가 어떻게 나뉘는가
3. 학습·검증·테스트를 어떻게 분리하는가
4. 결과를 어떤 숫자로 평가하는가
