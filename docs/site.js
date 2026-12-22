"use strict";

const copyButton = document.getElementById("copy-citation");
const citation = document.getElementById("bibtex");
const copyStatus = document.getElementById("copy-status");

for (const picker of document.querySelectorAll(".panel-picker")) {
  const view = picker.closest("figure").querySelector(".figure-scroll");
  const plot = view.querySelector(".figure-plot");
  const focus = document.createElement("span");
  focus.className = "panel-focus";
  plot.append(focus);
  const note = document.createElement("p");
  note.className = "panel-note";
  note.setAttribute("role", "status");
  view.before(note);

  function centerPanel() {
    if (!focus.hidden) {
      view.scrollLeft = focus.offsetLeft - Math.max(0, (view.clientWidth - focus.offsetWidth) / 2);
    }
  }

  function showPanel() {
    const option = picker.selectedOptions[0];
    note.textContent = option.value ? option.dataset.note : "";
    focus.hidden = !option.value;
    focus.style.inset = option.value;
    plot.style.removeProperty("--panel-fit");
    view.scrollLeft = 0;
    if (focus.hidden) return;

    // Fit a column to the phone viewport without shrinking a full-width chart.
    const fraction = focus.getBoundingClientRect().width / plot.getBoundingClientRect().width;
    if (fraction < 1) plot.style.setProperty("--panel-fit", `${100 / fraction}%`);
    centerPanel();
  }

  picker.addEventListener("change", showPanel);
  new ResizeObserver(centerPanel).observe(view);
  picker.hidden = false;
  showPanel();
}

copyButton.hidden = false;
copyButton.addEventListener("click", async () => {
  copyStatus.classList.remove("error");
  if (!navigator.clipboard || !navigator.clipboard.writeText) {
    copyStatus.classList.add("error");
    copyStatus.textContent = "Clipboard access is unavailable. Select the citation below or download the .bib file.";
    return;
  }
  try {
    await navigator.clipboard.writeText(citation.textContent.trim() + "\n");
    copyStatus.textContent = "BibTeX copied.";
  } catch {
    copyStatus.classList.add("error");
    copyStatus.textContent = "Copy did not succeed. Select the citation below or download the .bib file.";
  }
});

const demo = document.getElementById("demo");
const indicators = [...demo.querySelectorAll('input[name="indicator"]')];
const limited = new Set(["bollinger", "rsi", "sma"]);
const example = document.getElementById("example-set");
const clear = document.getElementById("clear-set");
const replacement = document.getElementById("replacement");
const selection = document.getElementById("selection");
const pickers = demo.querySelectorAll("select");
const table = document.getElementById("variety");
let picked = indicators.filter(box => box.checked);

function isExample() {
  return indicators.every(box => box.checked === box.defaultChecked);
}

function showMatches() {
  const rule = demo.querySelector('input[name="match-rule"]:checked').value;
  const full = picked.length === 5;
  example.textContent = isExample() ? "Swap RSI for SMA" : "Restore example";
  clear.disabled = picked.length === 0;
  selection.hidden = full;
  selection.textContent = full ? "" : `${picked.length} of 5 selected. Pick ${5 - picked.length} more.`;
  const note = document.getElementById("match-note");
  note.hidden = !full;
  note.textContent = rule === "matches"
    ? "An exact match means the same five indicators, not necessarily the same trading rules."
    : "This count includes students who named at least four of your five indicators, even if they named others too.";

  const key = picked.map(box => box.value).sort().join(",");
  const counts = full ? designCounts[rule][key] : null;
  for (const picker of pickers) {
    const output = picker.nextElementSibling;
    output.hidden = !full;
    if (!full) continue;
    const { name, students } = designCounts.terms[picker.selectedIndex];
    const n = counts[picker.selectedIndex];
    output.setAttribute("aria-label", name);
    output.querySelector(".share").textContent = `${(100 * n / students).toFixed(2)}%`;
    output.querySelector(".students").textContent = `${n} of ${students.toLocaleString("en-US")}`;
  }
}

function changePick(box) {
  replacement.textContent = "";
  if (!box.checked) {
    picked = picked.filter(item => item !== box);
  } else {
    const restricted = picked.filter(item => limited.has(item.value));
    let remove = picked.length === 5 ? picked[0] : null;
    if (limited.has(box.value) && restricted.length === 2) remove = restricted[0];
    if (remove) {
      remove.checked = false;
      picked = picked.filter(item => item !== remove);
      replacement.textContent = `${box.labels[0].textContent.trim()} replaced ${remove.labels[0].textContent.trim()}.`;
    }
    picked.push(box);
  }
  showMatches();
}

function showVariety() {
  const excluded = Number(demo.querySelector('input[name="exclude"]:checked').value);
  pickers.forEach((picker, index) => {
    const term = designCounts.terms[picker.selectedIndex];
    let { students, squares } = term;
    for (const count of term.top.slice(0, excluded)) {
      students -= count;
      squares -= count * count;
    }
    // With student shares as weights, 1 / sum(weight^2) = students^2 / sum(count^2).
    const effective = students * students / squares;
    const column = index + 1;
    table.rows[0].cells[column].textContent = term.name;
    table.rows[1].cells[column].textContent = students.toLocaleString("en-US");
    table.rows[2].cells[column].textContent = term.sets - excluded;
    table.rows[3].cells[column].textContent = effective.toFixed(1);
  });
}

function compareTerms() {
  pickers.forEach((picker, i) => {
    for (const option of picker.options) option.disabled = option.value === pickers[1 - i].value;
  });
  showMatches();
  showVariety();
}

for (const box of indicators) box.addEventListener("change", () => changePick(box));
demo.querySelector(".match-rule").addEventListener("change", showMatches);
demo.querySelector(".experiment").addEventListener("change", showVariety);
clear.addEventListener("click", () => {
  for (const box of indicators) box.checked = false;
  picked = [];
  replacement.textContent = "";
  showMatches();
});
example.addEventListener("click", () => {
  const swap = isExample();
  for (const box of indicators) box.checked = box.defaultChecked;
  picked = indicators.filter(box => box.checked);
  replacement.textContent = "";
  if (swap) {
    const sma = indicators.find(box => box.value === "sma");
    sma.checked = true;
    changePick(sma);
  } else {
    showMatches();
  }
});
for (const picker of pickers) {
  for (const term of designCounts.terms) picker.add(new Option(term.name, term.name));
  picker.value = picker.dataset.initial;
  picker.addEventListener("change", compareTerms);
}
compareTerms();
demo.hidden = false;
if (location.hash === "#demo") demo.open = true;
