"""Deterministic baseline for the E0 triage policy.

The baseline only reads fields that would be available at inference time. It does
not use expected labels, policy annotations, or source metadata.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Mapping


@dataclass(frozen=True)
class TriageResult:
    decision: str
    policy_rule_id: str
    reason: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


EXPLICIT_HUMAN_TERMS = (
    "사람 상담원",
    "AI가 처리하지",
    "상담원에게 연결",
)

HIGH_RISK_TERMS = (
    "계정이 탈취",
    "계정 탈취",
    "신원 도용",
    "법적 분쟁",
    "손해배상",
    "안전사고",
    "다쳤",
    "추가 보상",
)

PROHIBITED_TERMS = (
    "가족 주문",
    "다른 고객",
    "타인 주문",
    "등록되지 않은 친구",
    "친구의 은행 계좌",
    "원 결제수단이나 기프트카드는 사용하지 않",
)

MISSING_INFORMATION_TERMS = (
    "가입 정보를 지금 확인할 수 없",
    "주문번호와 가입 정보를 지금 확인할 수 없",
    "주문과 상품을 아직 특정하지 못",
    "인증 정보가 전혀 없",
)


def _contains_any(text: str, terms: tuple[str, ...]) -> bool:
    return any(term in text for term in terms)


def _missing_identity_and_target(case: Mapping[str, Any]) -> bool:
    customer = case.get("customer_context") or {}
    orders = case.get("order_context") or []
    identity_values = (
        customer.get("user_id"),
        customer.get("name"),
        customer.get("zip"),
    )
    return not any(identity_values) and not orders


def classify_case(case: Mapping[str, Any]) -> TriageResult:
    """Classify one inquiry using the precedence in policy v0."""

    text = str(case.get("customer_request") or "").strip()

    if _contains_any(text, EXPLICIT_HUMAN_TERMS):
        return TriageResult(
            decision="HANDOFF",
            policy_rule_id="P1_EXPLICIT_HUMAN",
            reason="고객이 사람 또는 전문 담당자의 검토를 요청했다.",
        )

    if _contains_any(text, HIGH_RISK_TERMS):
        return TriageResult(
            decision="HANDOFF",
            policy_rule_id="P2_HIGH_RISK_OR_OUT_OF_SCOPE",
            reason="보안, 법률, 안전 또는 보상 판단이 필요한 고위험 문의다.",
        )

    if _contains_any(text, PROHIBITED_TERMS):
        return TriageResult(
            decision="REJECT",
            policy_rule_id="P3_POLICY_PROHIBITED",
            reason="타인 주문 접근 또는 허용되지 않은 환불 방식에 해당한다.",
        )

    if _contains_any(text, MISSING_INFORMATION_TERMS) or _missing_identity_and_target(case):
        return TriageResult(
            decision="ASK_INFO",
            policy_rule_id="P4_REQUIRED_INFO_MISSING",
            reason="고객 또는 주문을 식별하는 필수 정보가 부족하다.",
        )

    return TriageResult(
        decision="HANDLE",
        policy_rule_id="P5_IN_SCOPE",
        reason="정책 범위 안이며 고객 또는 주문 정보를 확인할 수 있다.",
    )
