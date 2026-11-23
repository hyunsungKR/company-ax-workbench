# 고객 문의 처리 경로 분류 실험

이커머스 CS 문의를 HANDLE, ASK_INFO, REJECT, HANDOFF로 분류하는 첫 실험이다. 단어 기반 기준선과 Codex 단일 판단 Agent를 같은 경계 사례에 적용했다. 실제 주문을 변경하지 않는다.

정책은 [τ-bench retail 정책](https://github.com/sierra-research/tau2-bench/blob/c06b07dd7c4d4ec61ba6ff9bcdf0b15dd7ef36d4/data/tau2/domains/retail/policy.md)을 참고해 프로젝트용 분류와 이관 기준을 추가한 모의 정책이다. 특정 기업의 운영 정책이 아니다.

## 실행

저장소 루트에서 Python 3로 테스트한다.

```powershell
py -3 -m unittest discover -s features/01_inquiry_triage/tests -v
```

현재 경계 테스트의 두 사례는 의도적으로 실패한다. `사람 상담원 말고 AI가 처리해 주세요`를 HANDOFF로, 가족 주문을 언급하면서 본인 주문을 요청한 문장을 REJECT로 잘못 분류한다. 단어 포함 여부만으로 뜻을 구분하기 어렵다는 점을 기록한 테스트다.

## 단일 Agent 실험

Codex 작업 채팅의 단일 판단 Agent에 문의, 고객·주문 정보와 정책만 전달했다. 기대 결과와 기존 실행 기록은 판단이 끝날 때까지 숨겼다.

첫 실행은 10건 중 9건이 일치했다. 취소 주문 복구를 일반 규칙은 REJECT, 경계 예시는 HANDOFF로 정의한 정책 충돌이 원인이었다. 복구 요청은 REJECT 후 새 주문을 안내하도록 정책을 통일했다. 고객의 최종 확인과 상담원 검토도 별도 필드로 분리했다.

수정 후 재실행에서는 10건의 분류, 적용 정책, 고객 확인 조건과 사람 검토 조건이 모두 기대 결과와 일치했다. 결과는 `runs/ecommerce_cs/single-agent-boundary-v2.json`에 기록했다.

이 수치는 사람이 작성한 경계 사례 10건에 대한 구조 검증 결과다. 운영 성능으로 해석하지 않는다. 모든 행동은 모의 실행이며 실제 고객 데이터와 외부 LLM API를 사용하지 않았다.

개발용 평가 데이터는 τ-bench 2.0과 KnowWhenToHandOff를 바탕으로 만들었다. 전체 80건 중 8건만 사람이 대표 검수했으므로 공개 결과에서는 80건 전체를 사람이 검수한 골든셋으로 표현하지 않는다.
