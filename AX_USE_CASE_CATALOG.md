# AX 업무 자동화 포트폴리오 설계 카탈로그

조사 기준일: 2026-11-16  
B 에이전트 재검수 완료: GitHub 45개 추출, 공개 README 43개 확인, 24개 저장소의 코드·테스트·데이터·평가 파일 직접 검사

## 목적

AX 프로젝트를 실제 팀의 업무 개선 사례로 설계하기 위한 후보 목록이다. 모든 프로젝트는 다음 질문에 답해야 한다.

> 어느 팀이 어떤 데이터를 가지고 어떤 반복 업무를 수행하고 있었으며, 이를 어떤 기능으로 줄였고 결과를 어떻게 검증했는가.

## 링크 등급

- A: 실행 코드, 재현 가능한 데이터, 평가 또는 실패 분석이 함께 있다.
- B: 실행 코드와 업무 흐름은 분명하지만 품질 평가나 공개 데이터가 약하다.
- 참고: 구현보다 문제 정의, 글쓰기, 데이터셋, 평가 방법을 보기 위한 자료다.

`production-ready` 같은 자기소개 문구는 등급에 반영하지 않았다. 저장소 안의 데이터, 평가 코드, 테스트와 실패 기록을 기준으로 판단했다.

## 1. 고객지원팀

| 업무 | 구현할 기능 | 데이터 | 검증 기준 | 검수된 사례 |
|---|---|---|---|---|
| 문의 분류와 담당자 배정 | 문의 의도·긴급도·담당 팀을 분류하고 낮은 신뢰도는 직원에게 전달 | Customer Support on Twitter, 사람이 검수한 평가 세트 | 분류 F1, 긴급 문의 재현율, 잘못된 자동 처리 건수 | A · [Hiver AI Support Agent](https://github.com/sowmya-sagili/Hiver-AI-Support-Agent) |
| 주문 조회와 환불 처리 | 주문 DB 조회, 정책 검색, 환불 가능 여부 판단, 일정 금액 이상은 직원 승인 | Bitext 고객지원 데이터, 가상 주문 DB, 정책 문서, 30개 시나리오 | 도구 호출 정확도, 정책 근거성, 승인 없는 환불 0건 | A · [SupportMind](https://github.com/JeevBhambri/SupportMind) |
| 작은 고객지원 Agent | RAG 검색, 주문 조회, 환불 승인 대기열을 작은 앱으로 구현 | 가상 주문·정책, 평가용 문의 30건 | 정답률, 근거성, 에스컬레이션, 지연시간과 비용 | A · [HelpPilot](https://github.com/poysa213/HelpPilot) |

데이터·연구 참고: [Qwen DianJin](https://github.com/aliyun/qwen-dianjin)

## 2. 제품기획·서비스기획팀

| 업무 | 구현할 기능 | 데이터 | 검증 기준 | 검수된 사례 |
|---|---|---|---|---|
| VOC와 앱 리뷰 분석 | 리뷰를 주제·감정·기능 요청으로 분류하고 반복 이슈를 군집화 | CSV 형식의 상품·앱 리뷰 | 군집 일관성, 분류 정확도, 상위 이슈의 원문 근거율 | A · [ReviewLens](https://github.com/Arlikhozhaev/ReviewLens) |
| 제품 개선 리포트 | 리뷰별 속성 감정, 평점·본문 모순, 주요 문제와 개선안을 생성 | 공개 고객 리뷰 CSV | 속성 분류 정확도, 원문 인용률, 배치 실패율 | B · [Customer Review Analyzer](https://github.com/nishka155/customer-review-analyzer) |

포트폴리오 작성 참고: [Eugene Yan의 AI Reading Club](https://eugeneyan.com/writing/aireadingclub). 문제 정의, 요구사항 우선순위, UI·DB 설계, 구현과 회고가 한 글에 연결되어 있다.

## 3. 영업·사업개발팀

| 업무 | 구현할 기능 | 데이터 | 검증 기준 | 검수된 사례 |
|---|---|---|---|---|
| 회의 후속 업무 추출 | 전사문에서 결정, 행동 항목, 담당자, 기한과 미해결 질문을 근거 라인과 함께 추출 | 공개·합성 회의 전사문 | 항목 추출 F1, 담당자·기한 정확도, 근거 라인 일치율 | A · [Meeting to Action Agent](https://github.com/DeeptiNadkarni/meetingtoactionagent) |
| 회의 요약 품질 비교 | 여러 회의에서 요약, 행동 항목, 질문 답변을 평가 | QMSum·AMI 기반 20개 평가 세트, 120개 회의 | 요약 커버리지, 행동 항목 재현율, 사실 일치율 | A · [Meeting Intelligence](https://github.com/rishika-2230/meeting-intelligence) |
| 제안요청서 대응 | RFP 요구사항 추출, 사내 사례 검색, 저신뢰 답변 검토 대기열 생성 | 공개 RFP, 합성 회사 사례·서비스 문서 | 요구사항 커버리지, 근거 연결률, 저신뢰 탐지율 | B · [RFP Proposal Generator](https://github.com/YosraBenTaarit/rfp-proposal-generator) |

## 4. 마케팅팀

| 업무 | 구현할 기능 | 데이터 | 검증 기준 | 검수된 사례 |
|---|---|---|---|---|
| 산업 뉴스 모니터링 | 여러 RSS를 수집하고 중복 제거·주제 분류 후 일일 동향 보고서 생성 | Hacker News, TechCrunch 등 공개 RSS | 중복률, 핵심 기사 재현율, 출처 없는 요약 0건 | B · [Eugene Yan의 News Agents 글](https://eugeneyan.com/writing/news-agents), [코드](https://github.com/eugeneyan/news-agents) |

콘텐츠 생성만 보여주는 사례는 제외했다. 마케팅 프로젝트도 수집 데이터, 출처, 편집 전후 차이와 성과 지표를 검증할 수 있어야 한다.

## 5. 인사·조직문화팀

| 업무 | 구현할 기능 | 데이터 | 검증 기준 | 검수된 사례 |
|---|---|---|---|---|
| 신규 입사자 온보딩 | 직무별 30일 계획 생성, IT·교육·면담 과제 추적, 규정 질문 답변 | 샘플 사규, 온보딩 체크리스트, 직무 설명 | 필수 과제 누락률, 출처 정확도, 평가 시나리오 통과율 | A · [OnboardAI](https://github.com/hadizz/hr-onboarding) |
| 사내 규정 질의응답 | 역할별 접근권한을 적용하고 정책 PDF의 페이지를 인용해 답변 | 샘플 정책 문서, 검색 평가 케이스 | 검색 Hit@k, 인용 정확도, 근거 부족 시 답변 거절률 | A · [PolicyRAG](https://github.com/kemiHEX/PolicyRAG) |

채용 합격·탈락 판단보다 온보딩과 규정 검색이 개인 포트폴리오에 적합하다. 민감정보와 공정성 위험을 줄이면서 실제 업무 흐름을 보여줄 수 있다.

## 6. 사내 IT·경영지원·지식관리팀

| 업무 | 구현할 기능 | 데이터 | 검증 기준 | 검수된 사례 |
|---|---|---|---|---|
| 사내 문서 통합 검색 | GitHub·Notion·Drive·로컬 문서를 수집하고 출처와 함께 답변 | 공개 기술 문서, 정책 문서, 합성 사내 문서 | 검색 Recall@k, 인용 정확도, 문서 갱신 반영 시간 | A · [OpenDocuments](https://github.com/joungminsung/OpenDocuments) |
| 한국어 문서 검색 | PDF 파싱, 하이브리드 검색, 리랭킹, 평가와 모니터링 | 공공 문서 10개, Q&A 68개 | 검색 적중률, 답변 관련성·근거성, 실패 질의 | A · [urstory-rag](https://github.com/urstory/urstory-rag) |

대규모 평가 데이터: [EnterpriseRAG-Bench](https://github.com/onyx-dot-app/EnterpriseRAG-Bench). 구현 예제가 아니라 현실적인 사내 데이터 검색 평가용 벤치마크다.

## 7. 재무·회계팀

| 업무 | 구현할 기능 | 데이터 | 검증 기준 | 검수된 사례 |
|---|---|---|---|---|
| 매입 송장 접수 | PDF·이미지에서 필드를 추출하고 계산·VAT·중복·계좌 변경을 검사한 뒤 검토함으로 전달 | 가상 송장·영수증·명세서 36개와 정답 JSON | 필드 정확도, 검토 대상 재현율, 중복·인젝션 탐지율 | A · [Invoice Intake Agent](https://github.com/northkeellabs/invoice-intake-agent) |
| 발주·입고·송장 대조 | LLM은 문서 필드만 추출하고 코드는 PO·입고·송장을 3-way match | Odoo 형태 데이터와 30개 이상 시나리오 | 일치 판단 정확도, 수량·가격 오류 탐지율, 자동 승인 오류 | A · [Three-Way Match Agent](https://github.com/bwcaputo/phase1-three-way-match) |
| 거래 분류와 이상 분석 | 거래 분류, 규칙 기반 이상 탐지, LLM 검토, 재무 보고서 작성 | 라벨이 있는 가상 은행 거래 CSV | 분류 F1, 이상 탐지 정밀도·재현율, 계산 정확도 | A · [Financial Analysis Agent](https://github.com/AlejandroGuerra1823/financial-analysis-agent) |
| 경비 규정 감사 | 영수증 OCR, 경비 정책 검색, 한도·중복·증빙 누락 검사 | 합성 영수증과 경비 정책 | 위반 재현율, 오탐률, 판단 근거율 | B · [ExpenseAudit](https://github.com/AdwinTS/ExpenseAudit) |

## 8. 법무·컴플라이언스팀

| 업무 | 구현할 기능 | 데이터 | 검증 기준 | 검수된 사례 |
|---|---|---|---|---|
| 계약서 1차 검토 | 조항 분리, 위험 규칙 검사, 당사자별 의무와 기한 추출, 조항 검색 | 공개 계약서와 직접 심은 위험·의무 사례 | 조항 분리 정확도, 위험 탐지율, 의무·날짜 추출 F1 | A · [ContractGuard](https://github.com/jackson-marcus/Contract-Guard) |
| 규정 준수 문서 검색 | 규정·정책 문서를 검색하고 근거 인용, 가드레일, 추적 로그 제공 | 샘플 컴플라이언스 문서와 평가 케이스 | 검색 무결성, 환각률, 인용 정확도 | A · [RAG Evaluation Compliance Assistant](https://github.com/vectorfoundry-ai/rag-evaluation-compliance-assistant) |

법무 데이터: [CUAD 공식 저장소](https://github.com/TheAtticusProject/cuad). 406개 계약서와 전문가 조항 주석을 제공한다. 법률 판단을 자동 확정하는 기능보다 조항 추출, 근거 검색과 검토 지원으로 범위를 제한한다.

## 9. 데이터·BI팀

| 업무 | 구현할 기능 | 데이터 | 검증 기준 | 검수된 사례 |
|---|---|---|---|---|
| 자연어 데이터 조회 | 업무 용어 사전과 DB 스키마를 사용해 읽기 전용 SQL을 생성·검증·실행 | 재현 가능한 금융 분석 DB와 평가 픽스처 | SQL 실행 정확도, 데이터 근거율, 쓰기 SQL 차단률 | A · [Text-to-SQL Analytics Agent](https://github.com/martinmoll/Text-to-SQL-analytics-agent) |
| SQL 생성·수정 | 스키마와 예제 SQL을 검색한 뒤 BigQuery SQL을 생성·검증·수정 | banking 평가 YAML | 실행 정확도, 자동 수정 성공률, 잘못된 테이블 사용률 | A · [BigQuery Text2SQL Agent](https://github.com/VuSnow/text2sql-agent) |

전체 ML 운영 방법론 참고: [Made With ML](https://github.com/GokuMohandas/Made-With-ML). 특정 기능의 구현 사례가 아니라 데이터 품질, 학습, 평가, 배포 구조를 보는 자료다.

## 10. 개발·DevOps·SRE팀

| 업무 | 구현할 기능 | 데이터 | 검증 기준 | 검수된 사례 |
|---|---|---|---|---|
| 장애 초동 분석 | 로그·메트릭·배포 이력·런북을 수집하고 근거가 있는 원인 후보를 제시한 뒤 사람 승인을 기다림 | 합성 로그·메트릭·런북·예상 결과 | 올바른 원인 Top-k, 첫 행동 제안 시간, 근거 없는 주장 수 | A · [OpsPilot AI](https://github.com/yassine-magroun/opspilot-ai) |
| 안전한 장애 대응 계획 | 도구 허용목록, PII 제거, 승인, 추적과 평가를 적용한 대응 계획 생성 | 장애 평가 픽스처와 런북 | 안전 규칙 위반 수, 올바른 런북 검색률, 평가 루브릭 점수 | A · [AgentOps Triage PoC](https://github.com/annareshetnyak799-netizen/agentops-triage-poc) |

실제 제품 규모의 참고 사례: [IncidentFox](https://github.com/incidentfox/incidentfox). 개인 토이 프로젝트보다 크므로 기능 범위와 테스트 구조만 참고한다.

## 11. 보안팀

| 업무 | 구현할 기능 | 데이터 | 검증 기준 | 검수된 사례 |
|---|---|---|---|---|
| SOC 경보 조사 | Wazuh 경보를 보강하고 사건 흐름·분석·직원 검토·판정을 연결 | 공개·합성 SIEM 경보 | 공격 재현율, 오탐률, 조사 근거 완전성 | A · [SocTalk](https://github.com/soctalk/soctalk) |
| 보안 사고 분석 평가 | 로그·악성코드·피싱·포렌식 시나리오에서 에이전트 조사 성능 측정 | 25개 심층 사고와 135개 경보 시나리오 | 조사 성공률, 도구 선택, 근거와 최종 판정 일치율 | A · [SIABench 코드](https://github.com/llmslayer/SIABench), [데이터](https://huggingface.co/datasets/SIABench/SIA_Dataset) |
| 경량 경보 분류 | 공개 경보 데이터로 분류 모델과 LLM의 결과를 비교 | 공개 SOC 경보와 라벨 | 분류 F1, 오탐·미탐 분석, 모델별 비용 | B · [LLM SOC Alert Triage](https://github.com/c0deing/llm-soc-alert-triage) |

평가 하네스 참고: [SOC Triage Benchmark](https://github.com/shandure/soc-triage-benchmark). 공개 예제가 한 건이므로 프로젝트 구현보다 평가 구조를 참고한다.

## 12. 공급망·물류·운영팀

| 업무 | 구현할 기능 | 데이터 | 검증 기준 | 검수된 사례 |
|---|---|---|---|---|
| 공급망 관제 | 주문·배송·재고 KPI를 통합하고 지연·품절 위험을 탐지 | DataCo Smart Supply Chain | 위험 탐지 재현율, 예측 오차, 경보 리드타임 | A · [Supply Chain Control Tower](https://github.com/anandpdt/supply-chain-control-tower) |
| 수요 예측과 재주문 | 수요를 예측하고 재고·리드타임·안전재고로 발주 권고와 이유를 생성 | M5 Forecasting | MAE/WAPE, 품절률, 과잉재고, 계산 재현성 | B · [Inventory AI Copilot](https://github.com/Manish-Meshram26/inventory-ai-copilot) |

Inventory AI Copilot은 ML 파이프라인 참고로는 충실하지만 Agent 평가와 테스트가 약하다. 실제 프로젝트에서는 예측 정확도와 발주 정책의 업무 성과를 따로 평가해야 한다.

## 13. 제조·품질·설비팀

| 업무 | 구현할 기능 | 데이터 | 검증 기준 | 검수된 사례 |
|---|---|---|---|---|
| 설비 고장 예측 | 센서 데이터 품질 검사, 특징 생성, 모델 학습, 고장 위험과 설명 제공 | AI4I 2020 Predictive Maintenance 10,000건 | F1/PR-AUC, 고장 재현율, 데이터 품질 오류 탐지 | A · [Predictive Maintenance Pipeline](https://github.com/thanhmaitran/predictive-maintenance-ml-pipeline) |

기존 ML 프로젝트에 AX를 추가하려면 고장 예측에서 끝내지 않고 정비 매뉴얼 검색, 작업지시 초안, 부품 재고 확인과 담당자 승인까지 연결한다.

## 14. 연구·R&D팀

| 업무 | 구현할 기능 | 데이터 | 검증 기준 | 검수된 사례 |
|---|---|---|---|---|
| 논문 탐색과 근거 정리 | 연구 질문을 검색어로 나누고 관련 논문의 주장·방법·한계를 인용 | arXiv·Semantic Scholar·공개 논문 PDF | 관련 논문 Recall@k, 인용 정확도, 중복률 | A · [PaperQA](https://github.com/Future-House/paper-qa) |
| 연구 아이디어와 실험 계획 | 선행 연구, 가설, 실험, 분석과 보고서 단계를 나누고 사람 피드백 반영 | 공개 논문과 벤치마크 데이터 | 근거 없는 주장 수, 실험 재현 가능성, 사람 평가 | A · [Agent Laboratory](https://github.com/SamuelSchmidgall/AgentLaboratory) |

전체 데이터·학습·평가·배포 파이프라인 교육 자료: [LLM Twin Course](https://github.com/decodingai-magazine/llm-twin-course). 실험 기록 자동화 기능의 예제가 아니라 시스템 설계 학습 자료다.

## 검수 후 포트폴리오 우선순위

점수는 공개 데이터, 개인 구현 범위, AX 업무 설명력, 검증 가능성, 기존 경험 활용도를 각각 5점으로 평가한 결과다.

| 순위 | 프로젝트 | 데이터 | 범위 | AX 설명 | 검증 | 경험 활용 | 총점 |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | 제품기획팀 VOC 인텔리전스 | 5 | 5 | 5 | 5 | 5 | 25 |
| 2 | 재무팀 송장·3-way match Agent | 5 | 4 | 5 | 5 | 4 | 23 |
| 3 | 고객지원팀 안전한 주문·환불 Agent | 5 | 5 | 5 | 5 | 3 | 23 |
| 4 | 데이터팀 Text-to-SQL 분석 Agent | 5 | 4 | 5 | 5 | 4 | 23 |
| 5 | DevOps팀 장애 초동 분석 Copilot | 4 | 3 | 5 | 5 | 4 | 21 |
| 6 | 공급망팀 수요예측·재주문 Copilot | 5 | 4 | 5 | 2 | 5 | 21 |
| 7 | HR팀 온보딩 Agent | 4 | 5 | 5 | 4 | 3 | 21 |
| 8 | 법무팀 계약 검토 Copilot | 5 | 3 | 5 | 5 | 3 | 21 |
| 9 | 보안팀 SOC 경보 분석 Agent | 4 | 2 | 5 | 5 | 3 | 19 |

공급망 프로젝트는 현성님의 ML 경험과 잘 맞지만 공개 참고 사례의 Agent 평가가 재무·고객지원·Text-to-SQL보다 약하다. 따라서 첫 Agent 포트폴리오보다는 기존 ML 프로젝트를 AX로 확장하는 두 번째 트랙에 적합하다.
총점이 같은 후보는 검수된 참고 구현의 평가 근거와 첫 프로젝트 범위를 기준으로 순서를 정했다.

## 추천 포트폴리오 트랙

### 1단계: 제품기획팀 VOC 인텔리전스

- 텍스트 데이터 수집·전처리, 임베딩, 군집, 구조화 출력과 평가를 보여준다.
- 기획 개발자로서 사용자 문제와 기능 우선순위를 설명하기 좋다.
- 핵심 참고: [ReviewLens](https://github.com/Arlikhozhaev/ReviewLens)

### 2단계: 재무팀 송장·3-way match Agent

- PDF·이미지 파싱, 규칙과 LLM의 역할 분리, 사람 승인과 감사 로그를 보여준다.
- 핵심 참고: [Invoice Intake Agent](https://github.com/northkeellabs/invoice-intake-agent), [Three-Way Match Agent](https://github.com/bwcaputo/phase1-three-way-match)

### 3단계: 공급망팀 수요예측·재주문 Copilot

- 기존 ML 수요예측 결과를 재고·납기·발주 정책과 연결한다.
- 핵심 참고: [Supply Chain Control Tower](https://github.com/anandpdt/supply-chain-control-tower)

세 프로젝트는 텍스트, 문서·이미지, 정형 시계열이라는 서로 다른 데이터를 다룬다. 분류·검색·도구 호출·규칙 검증·사람 승인·모델 예측을 중복 없이 보여줄 수 있다.

## 프로젝트 설계 템플릿

1. 사용자: 어느 팀의 어떤 역할인가
2. 현재 업무: 입력 데이터, 처리 순서, 사용 도구, 결과물
3. 병목: 시간이 오래 걸리거나 오류가 나는 지점
4. 자동화 경계: AI가 제안할 일, 코드가 확정할 일, 사람이 승인할 일
5. 성공 기준: 품질, 시간, 비용과 안전 기준

블로그는 `문제 발견 → 기존 업무 흐름 → 데이터 → 기능 설계 → 구현 → 평가 → 실패와 개선` 순서로 작성한다. GitHub README에는 실행 방법, 데이터 출처와 라이선스, 아키텍처, 평가 데이터, 결과표와 제한사항을 포함한다.

## 다음 설계 단계

첫 상세 설계 대상은 `제품기획팀 VOC 인텔리전스`다. 다음 문서에서 사용자 업무 흐름, 데이터 후보, 기능 명세, 평가 데이터, 10일 구현 일정, 블로그 글 목차와 GitHub 구조를 확정한다.
