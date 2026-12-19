// DebugMentor frontend. All server text is inserted with textContent (no HTML injection).
const $ = (id) => document.getElementById(id);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
let currentAttempt = null;

async function api(url, body) {
  const opt = body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {};
  const res = await fetch(url, opt);
  let data = {};
  try { data = await res.json(); } catch (e) { /* non-JSON error */ }
  if (!res.ok) throw new Error(data.error || "Request failed.");
  return data;
}

// ---------- attempt list rendering (used on 3 pages) ----------
function renderAttempts(list, items, full) {
  list.replaceChildren();
  if (!items.length) { list.append(el("li", "muted", "No attempts yet.")); return; }
  const total = items.length;
  items.forEach((a, i) => {
    const li = el("li");
    const row = el("div", "row");
    row.append(el("b", null, `Attempt ${total - i}`));
    const ok = a.status === "success";
    row.append(el("span", "pill " + (ok ? "pass" : "fail"), ok ? "Successful" : "Failed"));
    li.append(row);
    if (!ok && a.error_type) li.append(el("div", null, `Error: ${a.error_type}  |  Concept: ${a.concept || "-"}` + (a.line_number ? `  |  Line ${a.line_number}` : "")));
    li.append(el("small", null, `${a.created_at} UTC` + (a.hint_level_shown ? `  |  Hint level shown: ${a.hint_level_shown}` : "")));
    if (full) {
      const d = el("details"); d.append(el("summary", null, "View code and details"));
      d.append(el("pre", null, a.code));
      if (a.error_message) d.append(el("pre", null, `${a.error_type}: ${a.error_message}`));
      if (a.explanation) d.append(el("p", null, a.explanation));
      if (ok && a.output) d.append(el("pre", null, a.output));
      li.append(d);
    }
    list.append(li);
  });
}

// ---------- practice page ----------
function initPractice() {
  const code = $("code"), gutter = $("gutter"), out = $("output");
  const updateGutter = () => { const n = code.value.split("\n").length; gutter.textContent = Array.from({ length: n }, (_, i) => i + 1).join("\n"); gutter.scrollTop = code.scrollTop; };
  code.addEventListener("input", updateGutter);
  code.addEventListener("scroll", () => { gutter.scrollTop = code.scrollTop; });
  code.addEventListener("keydown", (e) => {
    if (e.key === "Tab") { e.preventDefault(); const s = code.selectionStart; code.setRangeText("    ", s, code.selectionEnd, "end"); updateGutter(); }
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); run(); }
  });
  updateGutter();

  const refreshRecent = () => api("/api/history").then(d => renderAttempts($("recent"), d.attempts.slice(0, 5), false)).catch(() => {});
  const setOut = (text, cls) => { out.className = "output " + (cls || ""); out.replaceChildren(); return text; };

  async function run() {
    $("run").disabled = true; $("run").textContent = "Running...";
    $("feedback").hidden = true;
    try {
      const r = await api("/api/run", { code: code.value });
      currentAttempt = r.attempt_id;
      out.className = "output"; out.replaceChildren();
      if (r.status === "success") {
        out.classList.add("ok-out");
        out.append(el("div", "banner-ok", "\u2713 Code executed successfully"));
        out.append(el("div", null, "Output:\n" + (r.output || "(no output)")));
      } else {
        out.textContent = (r.output ? r.output + "\n" : "") + (r.error.traceback || "");
        showFeedback(r);
      }
      if (!r.saved) out.append(el("div", "muted", "\n(Note: this attempt could not be saved to history.)"));
    } catch (e) { out.className = "output"; out.textContent = e.message; }
    finally { $("run").disabled = false; $("run").textContent = "Run code"; refreshRecent(); }
  }

  function showFeedback(r) {
    const e = r.error, fb = $("feedback");
    $("fb-type").textContent = e.error_type;
    $("fb-line").textContent = e.line_number ?? "n/a";
    $("fb-msg").textContent = e.error_message || "(none)";
    $("fb-concept").textContent = e.concept;
    $("fb-code").textContent = e.relevant_code || "";
    $("fb-code-wrap").hidden = !e.relevant_code;
    const ai = !!r.feedback;
    $("ai-block").hidden = !ai; $("ai-down").hidden = ai; $("retry-only").hidden = ai;
    $("hints").replaceChildren();
    if (ai) {
      $("fb-explain").textContent = r.feedback.explanation;
      addHint(1, r.feedback.hint_level_1);
      $("hint2").disabled = !r.attempt_id; $("hint3").disabled = true;
    }
    fb.hidden = false;
    fb.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }
  function addHint(level, text) { const li = el("li"); li.append(el("b", null, `Level ${level}: `), document.createTextNode(text)); $("hints").append(li); }

  async function getHint(level) {
    const btn = $("hint" + level); btn.disabled = true;
    try {
      const r = await api("/api/hint", { attempt_id: currentAttempt, level });
      addHint(level, r.hint);
      if (level === 2) $("hint3").disabled = false;
    } catch (e) { btn.disabled = false; alert(e.message); }
  }
  const tryAgain = () => { $("feedback").hidden = true; code.focus(); };

  $("run").onclick = run;
  $("hint2").onclick = () => getHint(2);
  $("hint3").onclick = () => getHint(3);
  $("try-again").onclick = tryAgain; $("try-again-2").onclick = tryAgain;
  $("clear-code").onclick = () => { code.value = ""; updateGutter(); code.focus(); };
  $("clear-output").onclick = () => { out.className = "output muted"; out.textContent = "Run your code to see the result here."; };
  refreshRecent();
}

// ---------- history & dashboard ----------
function initHistory() {
  api("/api/history").then(d => renderAttempts($("history"), d.attempts, true))
    .catch(e => { $("history").replaceChildren(el("li", "muted", e.message)); });
}

function bars(list, pairs) {
  list.replaceChildren();
  if (!pairs.length) { list.append(el("li", "muted", "Nothing recorded yet.")); return; }
  const max = pairs[0][1];
  pairs.forEach(([name, n]) => { const li = el("li"); const bar = el("i"); bar.style.width = (n / max * 100) + "%"; const wrap = el("div"); wrap.append(bar); li.append(el("span", null, name), wrap, el("span", null, String(n))); list.append(li); });
}

function initDashboard() {
  api("/api/stats").then(s => {
    $("s-total").textContent = s.total; $("s-ok").textContent = s.successful; $("s-fail").textContent = s.failed;
    $("s-err").textContent = s.most_common_error || "-"; $("s-concept").textContent = s.most_common_concept || "-";
    const ul = $("insights"); ul.replaceChildren(); s.insights.forEach(t => ul.append(el("li", null, t)));
    bars($("err-bars"), s.errors); bars($("concept-bars"), s.concepts);
    renderAttempts($("recent"), s.recent, false);
  }).catch(e => { $("insights").replaceChildren(el("li", "muted", e.message)); });
}

const page = document.body.dataset.page;
if (page === "practice") initPractice();
if (page === "history") initHistory();
if (page === "dashboard") initDashboard();
