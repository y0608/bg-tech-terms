const REPO = "https://github.com/Y0608/bg-tech-terms";

const $ = (sel) => document.querySelector(sel);
const input = $("#q");
const results = $("#results");
const count = $("#count");
const empty = $("#empty");
const fieldsEl = $("#fields");

let terms = [];
let activeField = null;

const norm = (s) => s.toLocaleLowerCase("bg").normalize("NFKD").replace(/[̀-ͯ]/g, "").trim();

const esc = (s) =>
  String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

function plural(n) {
  return n === 1 ? "1 термин" : `${n} термина`;
}

// Higher score = better match. 0 = no match.
function score(term, q) {
  if (!q) return 1;
  let best = 0;
  for (const [text, weight] of term._keys) {
    if (text === q) best = Math.max(best, 100 * weight);
    else if (text.startsWith(q)) best = Math.max(best, 60 * weight);
    else if (text.includes(" " + q)) best = Math.max(best, 40 * weight);
    else if (text.includes(q)) best = Math.max(best, 20 * weight);
  }
  return best;
}

function renderTerm(t) {
  const aliases = t.en_aliases?.length ? ` <small>(${t.en_aliases.map(esc).join(", ")})</small>` : "";
  const alts = t.alternatives?.length
    ? `<p class="alts">Също: ${t.alternatives.map((a) => `<b>${esc(a)}</b>`).join(", ")}</p>`
    : "";
  const notes = t.notes ? `<p class="notes">${esc(t.notes)}</p>` : "";
  const sources = t.sources
    .map((s) => `<li><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.title)}</a></li>`)
    .join("");

  return `
    <li class="term" id="${esc(t.id)}">
      <div class="term-head">
        <span class="en">${esc(t.en)}${aliases}</span>
        <span class="tag">${esc(t.field)}</span>
      </div>
      <div class="bg-row">
        <span class="bg">${esc(t.bg)}</span>
        <button class="copy" data-copy="${esc(t.bg)}" title="Копирай">копирай</button>
      </div>
      ${alts}
      ${notes}
      <details>
        <summary>Източници (${t.sources.length})</summary>
        <ul>${sources}</ul>
        <a class="edit" href="${REPO}/issues/new?title=${encodeURIComponent(`Промяна: ${t.en}`)}" target="_blank" rel="noopener">Предложете промяна</a>
      </details>
    </li>`;
}

function render() {
  const q = norm(input.value);
  const matches = terms
    .filter((t) => !activeField || t.field === activeField)
    .map((t) => [t, score(t, q)])
    .filter(([, s]) => s > 0)
    .sort((a, b) => b[1] - a[1] || a[0].en.localeCompare(b[0].en))
    .map(([t]) => t);

  results.innerHTML = matches.map(renderTerm).join("");
  count.textContent = q || activeField ? `Намерени: ${plural(matches.length)}` : `Общо ${plural(terms.length)}`;
  empty.hidden = matches.length > 0;
  if (!matches.length) {
    const title = encodeURIComponent(`Нов термин: ${input.value.trim()}`);
    $("#suggest").href = `${REPO}/issues/new?title=${title}`;
  }

  const url = new URL(location.href);
  if (input.value.trim()) url.searchParams.set("q", input.value.trim());
  else url.searchParams.delete("q");
  history.replaceState(null, "", url);
}

function renderFields(fields) {
  const used = new Set(terms.map((t) => t.field));
  fieldsEl.innerHTML = fields
    .filter((f) => used.has(f))
    .map((f) => `<button type="button" aria-pressed="false">${esc(f)}</button>`)
    .join("");
}

fieldsEl.addEventListener("click", (e) => {
  const btn = e.target.closest("button");
  if (!btn) return;
  const field = btn.textContent;
  activeField = activeField === field ? null : field;
  for (const b of fieldsEl.children) b.setAttribute("aria-pressed", String(b.textContent === activeField));
  render();
});

results.addEventListener("click", async (e) => {
  const btn = e.target.closest(".copy");
  if (!btn) return;
  await navigator.clipboard.writeText(btn.dataset.copy);
  btn.textContent = "копирано ✓";
  setTimeout(() => (btn.textContent = "копирай"), 1200);
});

input.addEventListener("input", render);

fetch("terms.json")
  .then((r) => r.json())
  .then((data) => {
    terms = data.terms.map((t) => ({
      ...t,
      _keys: [
        [norm(t.en), 1],
        [norm(t.bg), 1],
        ...(t.en_aliases || []).map((a) => [norm(a), 0.9]),
        ...(t.alternatives || []).map((a) => [norm(a), 0.8]),
      ],
    }));
    renderFields(data.fields);
    input.value = new URLSearchParams(location.search).get("q") || "";
    render();
  })
  .catch(() => {
    count.textContent = "Речникът не можа да се зареди.";
  });
