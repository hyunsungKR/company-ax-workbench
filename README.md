# AX Agent 실습


| 기능 | 내용 |
| --- | --- |
| [고객 문의 처리 경로 분류](features/01_inquiry_triage/) | 이커머스 문의를 처리, 추가 정보 요청, 거절, 상담원 이관으로 분류한다. 규칙 기반과 Codex의 판단을 경계 사례에서 비교했다. |
| [영업 미팅 후속 업무](features/02_sales_meeting_followup/) | 회의록을 읽어 MCP로 모의 CRM을 조회하고, 근거가 붙은 후속 업무를 제안한다. 검수 화면에서 선택한 항목을 SQLite에 저장한다. |
| [업무 데이터 조회](features/03_product_analytics_text_to_sql/) | 한국어 질문을 SQL로 바꾼다. 화면에서 조회 기준과 SQL을 확인한 뒤 BigQuery의 GA4 공개 데이터에서 결과를 가져온다. |
