# B 에이전트 카탈로그 검수 기록

검수일: 2026-11-16

## 검수 범위

- 원본 카탈로그에서 GitHub 저장소 45개 추출
- 공개 README 43개 확인
- 24개 저장소를 직접 내려받아 코드, 테스트, 데이터, 평가 파일 검사
- 링크 존재 여부 자동 검사 병행

## 판정 기준

1. 팀의 실제 업무 문제가 명확한가
2. 실행 코드가 공개되어 있는가
3. 데이터 또는 재현 가능한 합성 데이터가 설명되어 있는가
4. 평가, 테스트, 실패 분석 중 하나 이상이 있는가
5. README나 블로그가 구현 내용을 설명하는가
6. 홍보 문구보다 저장소 안의 증거가 충분한가

## 삭제한 사례

| 사례 | 판정 이유 |
|---|---|
| `superintelligenceco/invoice-agent` | 공개 GitHub 저장소가 404다. |
| `Larsokillerz/AuditRAG` | 논문에는 저장소 주소가 있으나 현재 공개 저장소를 확인할 수 없다. |
| `msifoss/muse` | 소스코드 없이 프롬프트와 샘플 콘텐츠 중심이다. |
| `laxis-tech/laxis-mcp` | 파일 수가 적고 데이터와 평가가 없다. |
| `ronikdedhia/Nexus` | 여러 부서 기능을 묶은 데모이며 테스트와 평가가 없다. |
| `FabulaNox/agentic-soc-triage` | 코드와 테스트가 매우 적어 구현 근거가 약하다. |
| `ranisaw/-AI-Knowledge-Assistant` | 작은 단발성 저장소이며 강한 대체 사례가 있다. |
| `Ahb1104/legallens` | README에 비해 저장소가 작고 Windows에서 잘못된 파일명 때문에 체크아웃 문제가 확인됐다. |

## 보조 사례로 낮춘 자료

| 사례 | 판정 이유 |
|---|---|
| `xragrawal/AI-CRM` | 코드와 UI는 있으나 평가·테스트·재현 데이터가 없고 미완성 기능이 있다. |
| `Stallin-Sanamandra/Debrief` | 실제 앱은 있으나 추출 품질 평가와 데이터셋이 없다. |
| `anoopsinghji/HR-Policy-Assistant` | README에 비해 재현 데이터와 평가가 약하다. |
| `haqaliz/rereflect` | 제품 기능은 좋지만 평가 데이터와 품질 검증 사례가 없다. |
| `git-bonda108/supply-chain-agents` | 합성 멀티 에이전트 데모의 성격이 강하다. |
| `Onoeh/Manufacturing-Case` | 데이터 매핑과 지식 그래프 PoC이며 평가가 약하다. |

## 교체한 핵심 링크

- 송장 3-way match: [phase1-three-way-match](https://github.com/bwcaputo/phase1-three-way-match)
- 영업 회의 후속 업무: [meetingtoactionagent](https://github.com/DeeptiNadkarni/meetingtoactionagent)
- 회의 데이터와 평가: [meeting-intelligence](https://github.com/rishika-2230/meeting-intelligence)
- RFP 제안서: [rfp-proposal-generator](https://github.com/YosraBenTaarit/rfp-proposal-generator)
- 규정 준수 RAG: [rag-evaluation-compliance-assistant](https://github.com/vectorfoundry-ai/rag-evaluation-compliance-assistant)
- 보안 사고 평가: [SIABench](https://github.com/llmslayer/SIABench)
- 법무 데이터: [CUAD](https://github.com/TheAtticusProject/cuad)

## 검수 결과

카탈로그는 넓은 아이디어 목록에서 검증 가능한 구현 후보 중심으로 바뀌었다. 각 팀의 주 사례는 A 또는 B 등급으로 표시했고, 벤치마크·교육 자료·대규모 제품은 구현 사례와 분리했다.
