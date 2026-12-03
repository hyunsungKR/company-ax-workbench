"use strict";

const byId = (id) => document.getElementById(id);
const labels = { mobile: "모바일", desktop: "데스크톱", all: "모든 기기" };
const stages = [["sessions","방문 세션"],["viewed","상품 조회"],["cart","장바구니"],["purchased","구매"]];
const examples = {
  mobile: "2021년 1월 모바일은 구매까지 어디서 많이 빠졌어?",
  source: "2021년 1월 모바일 구매 퍼널을 최초 유입별로 보여줘.",
  ambiguous: "전환율 보여줘."
};
let last = null;
let pending = false;
let summary = "";

function element(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}

function parseQuestion(question) {
  if (/광고비|수익률|ROAS|환불|매출/i.test(question)) return {unsupported: true};
  const followUp = last && /(?:도|만)\s*(?:보여|바꿔)|그럼|유입별로도/.test(question);
  const month = /(?<!\d)12월/.test(question) ? "2020-12" :
    /(?<!\d)1월/.test(question) ? "2021-01" : followUp ? last.month : "";
  const device = /모바일|휴대폰/.test(question) ? "mobile" :
    /데스크톱|PC/i.test(question) ? "desktop" : /전체 기기|모든 기기/.test(question) ? "all" :
    followUp ? last.device : "";
  const group = /유입|채널/.test(question) ? "source" : "none";
  if (/202[2-9]|20[3-9]\d/.test(question) || (/2020년/.test(question) && month === "2021-01") ||
      (/2021년/.test(question) && month === "2020-12") ||
      /(?<!\d)(?:[2-9]|10|11)월/.test(question)) return {unsupported: true};
  if (!/전환|구매|장바구니|이탈|퍼널|유입|채널/.test(question) && !followUp) return {unsupported: true};
  return {month, device, group};
}

function inform(message) {
  byId("message").textContent = message;
}

function populate(filters) {
  for (const key of ["month","device","group"]) byId(key).value = filters[key];
}

function percent(n, d) {
  return d ? (100*n/d).toFixed(1) + "%" : "집계 없음";
}

function paint(data, filters) {
  const total = Object.fromEntries(stages.map(([key]) => [key, data.rows.reduce((n,row) => n + row[key], 0)]));
  const losses = [
    ["상품 조회 → 장바구니", total.viewed-total.cart, total.viewed],
    ["장바구니 → 구매", total.cart-total.purchased, total.cart]
  ].filter(([, , denominator]) => denominator > 0).sort((a,b) => b[1]/b[2]-a[1]/a[2]);
  const heading = filters.month + " · " + labels[filters.device] +
    (filters.group === "source" ? " · 최초 사용자 유입별" : " · 전체 합계");
  const loss = losses[0];
  byId("subtitle").textContent = heading;
  byId("finding").textContent = loss ? loss[0] + " · " + percent(loss[1],loss[2]) : "비교할 세션이 없습니다";
  byId("finding-detail").textContent = loss ? loss[2] + "개 세션 중 " + loss[1] + "개가 다음 단계로 이어지지 않았습니다." : "";
  const bars = byId("bars");
  bars.replaceChildren();
  for (const [key,label] of stages) {
    const line = element("div");
    line.className = "bar-line";
    const progress = element("progress");
    progress.max = total.sessions || 1;
    progress.value = total[key];
    progress.setAttribute("aria-label",label);
    line.append(element("span",label), progress, element("strong",total[key].toLocaleString("ko-KR")));
    bars.append(line);
  }
  byId("rows").replaceChildren(...data.rows.map(row => {
    const tr = element("tr");
    tr.append(element("th",row.segment), ...stages.map(([key]) => element("td",row[key])));
    tr.firstChild.scope = "row";
    return tr;
  }));
  byId("comparison").hidden = filters.group !== "source";
  byId("sql").textContent = data.sql + "\n\n" + JSON.stringify(data.params,null,2);
  summary = "[합성 데이터 실습] " + heading + "\n" + stages.map(([key,label]) => label+" "+total[key]).join(" · ") +
    "\n이탈률이 가장 큰 구간: " + byId("finding").textContent +
    "\n기준: 같은 세션에서 상품 조회 → 장바구니 → 구매 순서.";
  byId("content").hidden = false;
  byId("copy").hidden = false;
}

async function lookup(filters) {
  const params = new URLSearchParams(filters);
  byId("run").disabled = true;
  try {
    const response = await fetch("/api/funnel?" + params);
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "조회 실패");
    paint(data, filters);
    last = filters;
    pending = false;
    byId("run").textContent = "질문으로 조회";
    inform("조회 완료. 적용된 조건은 오른쪽에서 확인할 수 있어요.");
  } catch (error) {
    inform(error.message);
  } finally { byId("run").disabled = false; }
}

async function submit(event) {
  event.preventDefault();
  const question = byId("question").value.trim();
  if (!question) { inform("질문을 입력해 주세요."); return; }
  const filters = pending ? Object.fromEntries(["month","device","group"].map(k=>[k,byId(k).value])) : parseQuestion(question);
  if (filters.unsupported) {
    byId("copy").hidden = true;
    byId("content").hidden = true;
    byId("subtitle").textContent = "이 질문의 결과가 없습니다.";
    inform("예시 데이터에는 2020년 12월과 2021년 1월 구매 퍼널만 있어요.");
    return;
  }
  populate(filters);
  if (!filters.month || !filters.device) {
    byId("copy").hidden = true;
    byId("content").hidden = true;
    byId("subtitle").textContent = "조회 기준을 기다리는 중입니다.";
    pending = true;
    byId("run").textContent = "선택한 기준으로 조회";
    inform("어느 달, 어떤 기기의 전환을 볼까요? 아래에서 골라주세요.");
    byId(!filters.month ? "month" : "device").focus();
    return;
  }
  await lookup(filters);
}

function resetInput() {
  pending = false;
  byId("run").textContent = "질문으로 조회";
  inform("");
}

byId("question").addEventListener("input", resetInput);
byId("question-form").addEventListener("submit", submit);
for (const key of ["month","device","group"]) {
  byId(key).addEventListener("change", () => {
    pending = true;
    byId("run").textContent = "선택한 기준으로 조회";
    inform("선택한 기준으로 다시 조회할 수 있어요.");
  });
}
for (const button of document.querySelectorAll("[data-example]")) {
  button.addEventListener("click", () => {
    byId("question").value = examples[button.dataset.example];
    resetInput();
    byId("question-form").requestSubmit();
  });
}
byId("copy").addEventListener("click", async () => {
  try { await navigator.clipboard.writeText(summary); inform("회의용 요약을 복사했어요."); }
  catch { inform("브라우저에서 클립보드 접근을 허용해 주세요."); }
});
populate(parseQuestion(byId("question").value));
