const byId = (name) => document.getElementById(name);
const entry = byId("request");
const form = byId("ask-form");
const choices = byId("ask-choices");
let threadId = null;
let busy = false;
let finished = false;

function showError(message) {
  byId("ask-error").textContent = message;
  byId("ask-error").hidden = !message;
}

async function send(message) {
  if (busy || finished) return;
  busy = true;
  form.querySelectorAll("button").forEach((button) => { button.disabled = true; });
  choices.querySelectorAll("button").forEach((button) => { button.disabled = true; });
  const stateText = byId("ask-state");
  const previousStatus = stateText.textContent;
  if (message === "generate_sql") stateText.textContent = "Codex가 SQL 초안을 작성하고 있어요.";
  showError("");
  try {
    const response = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ request: message, thread_id: threadId }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    if (!threadId) byId("ask-original").textContent = message;
    threadId = data.thread_id;
    byId("ask-review").hidden = false;
    byId("ask-period").textContent = data.period;
    byId("ask-metric").textContent = data.metric;
    byId("ask-state").textContent = data.question || data.message;
    byId("scope-line").hidden = !data.attribution;
    byId("ask-scope").textContent = data.attribution || "";
    byId("ask-draft").hidden = !data.sql;
    byId("ask-sql").textContent = data.sql || "";
    byId("draft-title").textContent = data.draft_source === "Codex" ? "Codex가 작성한 SQL" : "최초 유입 값 확인 SQL";
    choices.replaceChildren();
    choices.hidden = !data.choices;
    for (const [value, label] of Object.entries(data.choices || {})) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = label;
      button.addEventListener("click", () => send(value));
      choices.append(button);
    }
    finished = !data.choices;
    entry.value = "";
    entry.placeholder = finished ? "다시 해보려면 ‘새로 시작’을 누르세요." :
      (data.status === "ready_for_codex" ? "오른쪽에서 Codex 실행 버튼을 누르세요." : "유입 기준을 답하거나 오른쪽에서 선택하세요.");
    if (!finished) entry.focus();
  } catch (error) {
    stateText.textContent = previousStatus;
    showError(error.message);
  } finally {
    busy = false;
    form.querySelectorAll("button").forEach((button) => { button.disabled = false; });
    choices.querySelectorAll("button").forEach((button) => { button.disabled = false; });
    byId("submit-request").disabled = finished;
    byId("example").disabled = Boolean(threadId);
    byId("campaign-example").disabled = Boolean(threadId);
    entry.disabled = finished;
  }
}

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
  finished = false;
  entry.disabled = false;
  entry.value = "";
  entry.placeholder = "2021년 1월에 구매한 사람 수를 알려줘";
  byId("submit-request").disabled = false;
  byId("example").disabled = false;
  byId("campaign-example").disabled = false;
  byId("ask-review").hidden = true;
  byId("ask-state").textContent = "질문에 답하면 조회 기준이 이곳에 표시됩니다.";
  showError("");
  entry.focus();
});
