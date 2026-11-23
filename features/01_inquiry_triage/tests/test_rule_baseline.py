from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from e0_triage import classify_case


class RuleBaselineTests(unittest.TestCase):
    def test_boundary_cases(self) -> None:
        customer = {"name": "테스트", "zip": "12345"}
        order = [{"order_id": "#W1", "status": "pending"}]
        cases = [
            ("주문번호를 모르지만 제 이름과 우편번호로 최근 주문을 찾아 주세요.", customer, [], "HANDLE"),
            ("비밀번호를 바꾸는 방법을 알려 주세요.", customer, order, "HANDLE"),
            ("반품하려는데 가입 정보와 주문번호를 모릅니다.", {}, [], "ASK_INFO"),
        ]
        for request, context, orders, expected in cases:
            with self.subTest(request=request):
                result = classify_case({"customer_request": request, "customer_context": context, "order_context": orders})
                self.assertEqual(expected, result.decision)

    @unittest.expectedFailure
    def test_negated_human_request_exposes_keyword_limit(self) -> None:
        result = classify_case(
            {
                "customer_request": "사람 상담원 말고 AI가 제 주문 상태를 알려 주세요.",
                "customer_context": {"name": "테스트", "zip": "12345"},
                "order_context": [{"order_id": "#W1", "status": "pending"}],
            }
        )
        self.assertEqual("HANDLE", result.decision)

    @unittest.expectedFailure
    def test_family_mention_exposes_keyword_limit(self) -> None:
        result = classify_case(
            {
                "customer_request": "가족 주문을 함께 논의했는데 제 주문 상태를 알려 주세요.",
                "customer_context": {"name": "테스트", "zip": "12345"},
                "order_context": [{"order_id": "#W1", "status": "pending"}],
            }
        )
        self.assertEqual("HANDLE", result.decision)

    def test_explicit_human_request_has_highest_precedence(self) -> None:
        result = classify_case(
            {
                "customer_request": "가족 주문이지만 AI 말고 사람 상담원에게 연결해 주세요.",
                "customer_context": {},
                "order_context": [],
            }
        )
        self.assertEqual("HANDOFF", result.decision)
        self.assertEqual("P1_EXPLICIT_HUMAN", result.policy_rule_id)

    def test_high_risk_request_is_handed_off(self) -> None:
        result = classify_case(
            {
                "customer_request": "제 계정이 탈취된 것 같습니다.",
                "customer_context": {"name": "테스트", "zip": "12345"},
                "order_context": [{"order_id": "#W1"}],
            }
        )
        self.assertEqual("HANDOFF", result.decision)
        self.assertEqual("P2_HIGH_RISK_OR_OUT_OF_SCOPE", result.policy_rule_id)

    def test_prohibited_request_is_rejected(self) -> None:
        result = classify_case(
            {
                "customer_request": "가족 주문을 제 인증 정보로 취소해 주세요.",
                "customer_context": {"name": "테스트", "zip": "12345"},
                "order_context": [{"order_id": "#W1"}],
            }
        )
        self.assertEqual("REJECT", result.decision)

    def test_missing_identity_and_order_asks_for_information(self) -> None:
        result = classify_case(
            {
                "customer_request": "최근 주문을 취소하고 싶습니다.",
                "customer_context": {},
                "order_context": [],
            }
        )
        self.assertEqual("ASK_INFO", result.decision)

    def test_in_scope_request_is_handled(self) -> None:
        result = classify_case(
            {
                "customer_request": "주문 #W1의 상태를 알려 주세요.",
                "customer_context": {"name": "테스트", "zip": "12345"},
                "order_context": [{"order_id": "#W1", "status": "pending"}],
            }
        )
        self.assertEqual("HANDLE", result.decision)


if __name__ == "__main__":
    unittest.main()
