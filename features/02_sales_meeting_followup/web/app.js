"use strict";
const el = (id) => document.getElementById(id);
const labels = {meeting_log:"회의 기록",task:"후속 태스크",email_draft:"메일 초안",next_contact:"연락·방문 일정",open_item:"미확정"};
let apiToken, active, mode = "replay", working = false, crmRevision = 0;

function node(tag, value, css) {
  const item = document.createElement(tag);
  if (value !== undefined) item.textContent = value;
  if (css) item.className = css;
  return item;
}
async function api(path, body) {
  const response = await fetch(path, body === undefined ? {} : {
    method:"POST",headers:{"Content-Type":"application/json","X-Workshop-Token":apiToken},body:JSON.stringify(body)
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error);
  return result;
}
function note(message, error = false) {
  el("status").textContent = message;
  el("status").classList.toggle("error",error);
}
function busy(value) {
  working = value;
  for (const id of ["meeting","replay","live"]) el(id).disabled = value;
  el("approve").disabled = value || !active;
}
function clearProposal() {
  active = null;
  el("items").replaceChildren();
  el("tools").hidden = true;
  el("source").textContent = "대기 중";
  el("approve").disabled = true;
}
async function showMeeting() {
  clearProposal();
  el("transcript").textContent = "회의록을 여는 중…";
  const key = el("meeting").value;
  const data = await api("/api/meeting?id=" + encodeURIComponent(key));
  if (el("meeting").value === key) el("transcript").textContent = data.transcript;
  note("저장된 결과를 열거나 Codex로 새로 분석하세요.");
}
async function showCRM() {
  const seq = ++crmRevision;
  const result = await api("/api/crm?id=" + encodeURIComponent(el("company").value) + "&mode=" + mode);
  if (seq !== crmRevision) return;
  const box = el("crm");
  box.replaceChildren(node("h3",result.company.legal_name),
    node("p",result.company.company_id + " · " + result.company.industry,"muted"),
    node("h3","고객 담당자"), node("p",result.contacts.map(c=>c.full_name+" "+c.title).join(" / ") || "등록된 담당자 없음"),
    node("h3","열린 영업 기회"));
  for (const opportunity of result.opportunities) {
    box.append(node("p",opportunity.opportunity_name + " · " + opportunity.stage));
  }
  if (!result.opportunities.length) box.append(node("p","열린 영업 기회 없음","muted"));
  box.append(node("h3","승인 후 저장된 기록"));
  if (!result.records.length) box.append(node("p","아직 저장된 기록이 없습니다.","muted"));
  for (const record of result.records) {
    const entry = node("div",undefined,"entry");
    entry.append(node("strong",labels[record.kind] + " · " + record.meeting), node("p",record.text));
    if (record.owner || record.date) entry.append(node("p",[record.owner,record.date].filter(Boolean).join(" · "),"muted"));
    box.append(entry);
  }
}
function showProposal(data) {
  const calls = el("calls");
  calls.replaceChildren();
  for (const call of data.calls) {
    const details = node("details");
    details.append(node("summary",call.tool + " · " + (call.result.status || call.status)));
    details.append(node("pre",JSON.stringify({입력:call.arguments,응답:call.result},null,2),"call"));
    calls.append(details);
  }
  el("tools").hidden = false;
  el("items").replaceChildren();
  data.report.items.forEach((item,index) => {
    const box = node("article",undefined,"entry");
    const title = node("label");
    title.textContent = labels[item.kind] + (item.owner ? " · " + item.owner : "") + (item.date ? " · " + item.date : "");
    if (item.kind === "open_item") {
      box.append(title,node("p",item.text));
    } else {
      const check = node("input"); check.type = "checkbox"; check.dataset.number = index+1;
      check.setAttribute("aria-label",labels[item.kind] + " " + (index+1) + " 선택");
      title.prepend(check);
      const input = node("textarea"); input.value = item.text;
      input.setAttribute("aria-label",labels[item.kind] + " 문구 " + (index+1));
      box.append(title,input);
    }
    const evidence = node("details",undefined,"evidence");
    evidence.append(node("summary","회의록 근거"),node("p",item.evidence));
    box.append(evidence);
    el("items").append(box);
  });
}
async function analyze(kind) {
  if (working) return;
  clearProposal();
  busy(true);
  note(kind === "live" ? "Codex가 회의록을 읽고 CRM을 조회하고 있습니다…" : "저장된 결과를 여는 중…");
  try {
    const result = await api("/api/analyze",{meeting:el("meeting").value,mode:kind});
    mode = kind;
    active = result.run;
    el("company").value = result.report.company_id;
    el("source").textContent = kind === "live" ? "새 분석" : "저장된 결과";
    el("book").textContent = kind === "live" ? "실습 CRM" : "연습 DB";
    showProposal(result);
    note("원문을 확인하고 기록할 항목만 체크하세요. 문구는 저장 전에 고칠 수 있어요.");
    await showCRM();
  } catch (error) { note(error.message,true); }
  finally { busy(false); }
}
async function approve() {
  if (!active || working) return;
  const items = [...el("items").querySelectorAll("input:checked")].map(check=>({
    number:Number(check.dataset.number),text:check.closest("article").querySelector("textarea").value
  }));
  if (!items.length) { note("저장할 항목을 하나 이상 체크하세요.",true); return; }
  busy(true);
  try {
    const result = await api("/api/approve",{run:active,items});
    active = null;
    el("company").value = result.company;
    note(result.saved + "개 항목을 저장했습니다. 모의 CRM에서 확인하세요.");
    for (const control of el("items").querySelectorAll("input,textarea")) control.disabled = true;
    await showCRM();
  } catch (error) { note(error.message,true); }
  finally { busy(false); }
}
async function init() {
  const data = await api("/api/workspace");
  apiToken = data.token;
  for (const item of data.meetings) el("meeting").add(new Option(item.id + " · " + item.title,item.id));
  for (const company of data.companies) el("company").add(new Option(company.legal_name,company.company_id));
  el("meeting").onchange = () => showMeeting().catch(error=>note(error.message,true));
  el("company").onchange = () => showCRM().catch(error=>note(error.message,true));
  el("replay").onclick = () => analyze("replay");
  el("live").onclick = () => analyze("live");
  el("approve").onclick = approve;
  await Promise.all([showMeeting(),showCRM()]);
}
init().catch(error=>note(error.message,true));
