const byId = (name) => document.getElementById(name);
const entry = byId("request");
const form = byId("ask-form");
const choices = byId("ask-choices");
let threadId = null;
let busy = false;
let awaitingApproval = false;

function renderResult(result) {
  byId("query-result").hidden = !result;
  const table = byId("query-result-table");
  table.replaceChildren();
  if (!result) return;
  const count = result.total_rows ?? result.rows.length;
  const message = count > result.rows.length ? `${count}행 중 ${result.rows.length}행 표시` : `${count}행`;
  byId("query-result-info").textContent = `${result.source} · ${message}`;
  const head = table.createTHead().insertRow();
  for (const name of result.columns) {
    const cell = document.createElement("th");
    cell.scope = "col";
    cell.textContent = name;
    head.append(cell);
  }
  const body = table.createTBody();
  for (const row of result.rows) {
    const tr = body.insertRow();
    for (const value of row) tr.insertCell().textContent = value ?? "—";
  }
}

function showError(message) {
  byId("ask-error").textContent = message;
  byId("ask-error").hidden = !message;
}

async function send(message) {
  if (busy) return;
  busy = true;
  form.querySelectorAll("button").forEach((button) => { button.disabled = true; });
  choices.querySelectorAll("button").forEach((button) => { button.disabled = true; });
  const stateText = byId("ask-state");
  const previousStatus = stateText.textContent;
  const isExecution = message === "run_bigquery";
  const run = byId("run-bigquery");
  run.disabled = true;
  if (threadId) stateText.textContent = isExecution ? "BigQuery에서 조회하고 있어요." : "Codex가 요청을 확인하고 있어요.";
  showError("");
  try {
    const response = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ request: message, thread_id: threadId }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    if (!isExecution && message !== "generate_sql") byId("ask-original").textContent = message;
    threadId = data.thread_id;
    byId("ask-review").hidden = false;
    byId("ask-state").textContent = data.question || data.explanation;
    byId("ask-basis").hidden = !data.basis;
    byId("ask-basis").textContent = data.basis || "";
    byId("ask-draft").hidden = !data.sql;
    byId("ask-sql").textContent = data.sql || "";
    renderResult(data.query_result);
    choices.replaceChildren();
    choices.hidden = !data.choices;
    for (const [value, label] of Object.entries(data.choices || {})) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = label;
      button.addEventListener("click", () => send(value));
      choices.append(button);
    }
    awaitingApproval = data.status === "ready_for_codex";
    entry.value = "";
    entry.placeholder = awaitingApproval ? "오른쪽에서 Codex 실행 버튼을 누르세요." : "조건을 답하거나 이어서 질문하세요.";
  } catch (error) {
    stateText.textContent = previousStatus;
    showError(error.message);
  } finally {
    busy = false;
    run.disabled = !byId("query-result").hidden;
    form.querySelectorAll("button").forEach((button) => { button.disabled = false; });
    choices.querySelectorAll("button").forEach((button) => { button.disabled = false; });
    byId("submit-request").disabled = awaitingApproval;
    byId("example").disabled = Boolean(threadId);
    byId("campaign-example").disabled = Boolean(threadId);
    entry.disabled = awaitingApproval;
    if (!awaitingApproval) entry.focus();
  }
}

byId("run-bigquery").addEventListener("click", () => send("run_bigquery"));
form.addEventListener("submit", (event) => {
  event.preventDefault();
  if (entry.value.trim()) send(entry.value.trim());
});
byId("example").addEventListener("click", () => {
  entry.value = "2021년 1월에 구매한 사람 수를 알려줘";
  entry.focus();
});
byId("campaign-example").addEventListener("click", () => {
  entry.value = "지난달 캠페인으로 들어와서 구매한 사람 수를 알려주세요.";
  entry.focus();
});
byId("reset").addEventListener("click", () => {
  threadId = null;
  awaitingApproval = false;
  entry.disabled = false;
  entry.value = "";
  entry.placeholder = "2021년 1월에 구매한 사람 수를 알려줘";
  byId("submit-request").disabled = false;
  byId("example").disabled = false;
  byId("campaign-example").disabled = false;
  byId("ask-review").hidden = true;
  renderResult(null);
  byId("run-bigquery").disabled = false;
  byId("ask-state").textContent = "요청에 사용한 조회 기준이 이곳에 표시됩니다.";
  showError("");
  entry.focus();
});
