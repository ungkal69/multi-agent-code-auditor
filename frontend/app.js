const $ = (id) => document.getElementById(id);

const SAMPLE = `def fetch(items=[]):
    items.append('x')
    try:
        return items
    except:
        print('oops')
`;

function init() {
  const code = $("code");
  if (!code.value.trim()) code.value = SAMPLE;
  $("run").addEventListener("click", runAudit);
}

async function runAudit() {
  const status = $("status");
  status.textContent = "Running 4-agent pipeline…";
  $("results").classList.add("hidden");

  try {
    const res = await fetch("/api/audit/snippet", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code: $("code").value, filename: "snippet.py" }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const report = await res.json();
    render(report);
    status.textContent = `Done in ${report.elapsed_seconds}s`;
  } catch (err) {
    status.textContent = `Error: ${err.message}`;
  }
}

function render(report) {
  $("results").classList.remove("hidden");
  $("summary").textContent = report.summary;
  $("raw").textContent = JSON.stringify(report, null, 2);
  const tbody = $("rows");
  tbody.innerHTML = "";
  report.analyzed.forEach((analyzed, idx) => {
    const proposal = report.proposals[idx];
    const verification = report.verifications[idx];
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${idx + 1}</td>
      <td>${analyzed.priority}</td>
      <td>${analyzed.issue.kind}</td>
      <td>${analyzed.issue.file}:${analyzed.issue.line}</td>
      <td>${proposal.confidence.toFixed(2)}</td>
      <td>${verification.passed ? "yes" : "no"}</td>
      <td>${escapeHtml(proposal.fix_description)}</td>
    `;
    tbody.appendChild(tr);
  });
}

function escapeHtml(s) {
  return s.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
}

init();
