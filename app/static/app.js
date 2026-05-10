const form = document.getElementById("scan-form");
const progressSection = document.getElementById("progress");
const progressInner = document.getElementById("progress-inner");
const progressText = document.getElementById("progress-text");
const resultsSection = document.getElementById("results");
const summaryCards = document.getElementById("summary-cards");
const resultsTbody = document.querySelector("#results-table tbody");

function selectedValues(name) {
  return [...document.querySelectorAll(`input[name="${name}"]:checked`)].map((el) => el.value);
}

function badge(status) {
  return `<span class="badge ${status}">${status}</span>`;
}

function escapeHtml(input) {
  return String(input ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

async function fetchJson(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`Request failed (${res.status})`);
  return await res.json();
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  resultsSection.classList.add("hidden");
  progressSection.classList.remove("hidden");
  progressInner.style.width = "0%";
  progressText.textContent = "Queued...";

  const payload = {
    application_url: document.getElementById("application_url").value,
    username: document.getElementById("username").value || null,
    password: document.getElementById("password").value || null,
    login: {
      login_url: document.getElementById("login_url").value || null,
      username_selector: document.getElementById("username_selector").value,
      password_selector: document.getElementById("password_selector").value,
      submit_selector: document.getElementById("submit_selector").value,
    },
    app_name: document.getElementById("app_name").value || null,
    app_type: document.getElementById("app_type").value || null,
    crawl_depth: Number(document.getElementById("crawl_depth").value || 2),
    max_pages: Number(document.getElementById("max_pages").value || 25),
    paths_to_skip: (document.getElementById("paths_to_skip").value || "")
      .split(",")
      .map((x) => x.trim())
      .filter(Boolean),
    browsers: selectedValues("browsers"),
    viewports: selectedValues("viewports"),
    categories: selectedValues("categories"),
  };

  const startResponse = await fetch("/api/scan", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!startResponse.ok) {
    progressText.textContent = "Failed to start scan.";
    return;
  }

  const { run_id: runId } = await startResponse.json();

  const poll = setInterval(async () => {
    try {
      const status = await fetchJson(`/api/scan/${runId}/status`);
      progressInner.style.width = `${status.percent}%`;
      progressText.textContent = `${status.current_step} (${status.percent}%)`;

      if (["completed", "failed"].includes(status.status)) {
        clearInterval(poll);
        if (status.status === "completed") {
          const report = await fetchJson(`/api/scan/${runId}/report.json`);
          renderResults(runId, report.results);
        } else {
          progressText.textContent = `Scan failed: ${status.error || "Unknown error"}`;
        }
      }
    } catch (err) {
      clearInterval(poll);
      progressText.textContent = `Error polling status: ${err}`;
    }
  }, 2000);
});

function renderResults(runId, results) {
  progressSection.classList.add("hidden");
  resultsSection.classList.remove("hidden");

  const categoryCounts = {};
  for (const item of results) {
    if (!categoryCounts[item.category]) {
      categoryCounts[item.category] = { pass: 0, warn: 0, fail: 0, info: 0 };
    }
    categoryCounts[item.category][item.status] = (categoryCounts[item.category][item.status] || 0) + 1;
  }

  summaryCards.innerHTML = "";
  for (const [category, counts] of Object.entries(categoryCounts).sort(([a], [b]) => a.localeCompare(b))) {
    const div = document.createElement("div");
    div.className = "card";
    div.textContent = `${category}: P${counts.pass}/W${counts.warn}/F${counts.fail}/I${counts.info}`;
    summaryCards.appendChild(div);
  }

  resultsTbody.innerHTML = "";
  let currentCategory = "";
  for (const item of [...results].sort((a, b) => a.category.localeCompare(b.category))) {
    if (item.category !== currentCategory) {
      currentCategory = item.category;
      const groupRow = document.createElement("tr");
      groupRow.innerHTML = `<td colspan="6"><strong>${escapeHtml(currentCategory)}</strong></td>`;
      resultsTbody.appendChild(groupRow);
    }
    const row = document.createElement("tr");
    row.innerHTML = `
      <td>${escapeHtml(item.category)}</td>
      <td>${escapeHtml(item.name)}</td>
      <td>${badge(escapeHtml(item.status))}</td>
      <td>${escapeHtml(item.severity)}</td>
      <td>${escapeHtml(item.details)}</td>
      <td>${escapeHtml(item.suggested_fix)}</td>
    `;
    resultsTbody.appendChild(row);
  }

  document.getElementById("dl-html").href = `/api/scan/${runId}/report.html`;
  document.getElementById("dl-json").href = `/api/scan/${runId}/report.json`;
  document.getElementById("dl-csv").href = `/api/scan/${runId}/test-cases.csv`;
  document.getElementById("dl-cases-json").href = `/api/scan/${runId}/test-cases.json`;
}
