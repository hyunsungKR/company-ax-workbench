# 고객 문의 처리 경로 분류 실험

이커머스 CS 문의를 HANDLE, ASK_INFO, REJECT, HANDOFF로 분류하는 첫 실험이다. 현재 코드는 단어 기반 기준선이며 AI 모델이나 주문 시스템을 호출하지 않는다. 실제 주문을 변경하지 않는다.

정책은 [τ-bench retail 정책](https://github.com/sierra-research/tau2-bench/blob/c06b07dd7c4d4ec61ba6ff9bcdf0b15dd7ef36d4/data/tau2/domains/retail/policy.md)을 참고해 프로젝트용 분류와 이관 기준을 추가한 모의 정책이다. 특정 기업의 운영 정책이 아니다.

## 실행

저장소 루트에서 Python 3로 테스트한다.

```powershell
py -3 -m unittest discover -s features/01_inquiry_triage/tests -v
```

현재 경계 테스트의 두 사례는 의도적으로 실패한다. `사람 상담원 말고 AI가 처리해 주세요`를 HANDOFF로, 가족 주문을 언급하면서 본인 주문을 요청한 문장을 REJECT로 잘못 분류한다. 단어 포함 여부만으로 뜻을 구분하기 어렵다는 점을 기록한 테스트다.

## Agent 실험과 한계

별도로 Codex 작업 채팅을 이용해 모의 문의 한 건을 고객·주문 확인, 정책 판단, 검수 역할로 나눠 실행했다. 타인 주문 조회·취소 요청에 REJECT가 나왔고 기대 결과와 일치했다. 단일 사례 결과이며 자동화된 Agent 프로그램의 성능 평가가 아니다. 주문 조회 API, RAG, 실제 상담원 이관 기능은 구현하지 않았다.

개발용 평가 데이터는 τ-bench 2.0과 KnowWhenToHandOff를 바탕으로 만들었으며, 이 공개 범위에는 고객·계정 형태의 원본 데이터와 실행 로그를 포함하지 않는다. 전체 80건 중 8건만 사람이 대표 검수했다.
