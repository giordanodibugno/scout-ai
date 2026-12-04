"use strict";
const byId = id => document.getElementById(id);
const make = (tag, text) => {
  const el = document.createElement(tag);
  el.textContent = text;
  return el;
};
const width = 370, height = 295;
let map, bases, selected = "F", lastRun, timer, busy = false;
let editor;
const roads = new Map();

function place(element, [x, y]) {
  element.style.left = (100 * (x + 30) / width) + "%";
  element.style.top = (100 * (y + 27) / height) + "%";
}

function prepareRoads() {
  for (const {origin, destination, travel_time} of map.edges) {
    const a = map.positions[origin], b = map.positions[destination];
    const points = [a];
    if (a[0] !== b[0] && a[1] !== b[1]) {
      const verticalFirst = destination === "C7" || origin === "east_c6";
      points.push(verticalFirst ? [a[0], b[1]] : [b[0], a[1]]);
    }
    points.push(b);
    roads.set(origin + "/" + destination, {points, minutes: travel_time});
    roads.set(destination + "/" + origin, {points: points.slice().reverse(), minutes: travel_time});
  }
}

function drawMap() {
  const canvas = document.querySelector("canvas");
  const scale = window.devicePixelRatio || 1;
  canvas.width = Math.round(canvas.clientWidth * scale);
  canvas.height = Math.round(canvas.clientHeight * scale);
  const ctx = canvas.getContext("2d");
  ctx.scale(canvas.width / width, canvas.height / height);
  ctx.translate(30, 27);
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  for (const [color, weight] of [["#bed1c1", 7], ["#fffef6", 5], ["#578e78", 1.2]]) {
    ctx.strokeStyle = color;
    ctx.lineWidth = weight;
    for (const edge of map.edges) {
      const {points} = roads.get(edge.origin + "/" + edge.destination);
      ctx.beginPath();
      ctx.moveTo(...points[0]);
      for (const point of points.slice(1)) ctx.lineTo(...point);
      ctx.stroke();
    }
  }
  ctx.fillStyle = "#536b60";
  const labelSize = Math.max(7, 10 * width / canvas.clientWidth);
  ctx.font = "italic " + labelSize + "px Arial";
  ctx.fillText("Via Carlo Porta", 178, 63);
  ctx.fillText("Viale De Sanctis", 168, 152);
  ctx.fillText("Via Pietro Giordani", 153, 256);
}

function stop() {
  clearInterval(timer);
  timer = null;
  byId("play").textContent = "Riproduci";
}

function invalidate() {
  stop();
  lastRun = null;
  byId("results").hidden = true;
  byId("patrols").replaceChildren();
  byId("resultLink").hidden = true;
  byId("replayPanel").hidden = true;
  byId("inventories").hidden = true;
  byId("liveClock").hidden = true;
  byId("status").textContent = "";
}

function showBases() {
  const controls = byId("bases"), markers = byId("markers");
  byId("baseCount").textContent = Object.keys(bases).length + " basi · " + map.sites.length + " siti";
  byId("mapHint").textContent = "Scegli un sito per " + selected + ". Se è occupato, le due basi si scambiano.";
  controls.replaceChildren();
  markers.replaceChildren();
  for (const base of Object.keys(bases)) {
    const button = make("button", base + " · " + bases[base]);
    button.type = "button";
    button.setAttribute("aria-label", "Seleziona base " + base + " in " + bases[base]);
    button.setAttribute("aria-pressed", base === selected);
    button.onclick = () => {
      selected = base;
      showBases();
      controls.querySelector('[aria-pressed="true"]').focus();
    };
    controls.append(button);
  }
  const start = make("span", "P");
  start.className = "pin start";
  place(start, map.positions[map.start]);
  markers.append(start);
  for (const site of map.sites) {
    const owner = Object.keys(bases).find(base => bases[base] === site);
    const marker = make("button", owner ? site + " · " + owner : site);
    marker.className = owner ? "pin assigned" : "pin";
    marker.type = "button";
    marker.classList.toggle("current", owner === selected);
    marker.dataset.site = site;
    marker.setAttribute("aria-label", "Posiziona " + selected + " in " + site + (owner ? ", occupato da " + owner : ""));
    place(marker, map.positions[site]);
    marker.onclick = () => {
      if (busy || bases[selected] === site) return;
      invalidate();
      if (owner) bases[owner] = bases[selected];
      bases[selected] = site;
      showBases();
      markers.querySelector('[data-site="' + site + '"]').focus();
    };
    markers.append(marker);
  }
  showBaseRules();
}

function toggleName(list, name, enabled) {
  const index = list.indexOf(name);
  if (enabled && index < 0) list.push(name);
  if (!enabled && index >= 0) list.splice(index, 1);
}

function itemCheck(label, checked, change) {
  const check = document.createElement("input");
  check.type = "checkbox";
  check.checked = checked;
  check.setAttribute("aria-label", label);
  check.onchange = () => change(check.checked);
  return check;
}

function showCatalog() {
  const list = byId("items");
  list.replaceChildren();
  for (const item of editor.items) {
    const row = document.createElement("li"), label = document.createElement("label");
    label.append(itemCheck(item + " alla partenza", editor.starting_items.includes(item),
      enabled => toggleName(editor.starting_items, item, enabled)), " " + item);
    const remove = make("button", "Elimina");
    remove.type = "button";
    remove.setAttribute("aria-label", "Elimina oggetto " + item);
    remove.onclick = () => {
      invalidate();
      toggleName(editor.items, item, false);
      toggleName(editor.starting_items, item, false);
      for (const rule of Object.values(editor.rules)) {
        for (const values of Object.values(rule)) toggleName(values, item, false);
      }
      showCatalog();
      showBaseRules();
    };
    row.append(label, remove);
    list.append(row);
  }
}

function showBaseRules() {
  const rule = editor.rules[selected], table = byId("itemRules");
  byId("ruleTitle").textContent = "Oggetti della base " + selected;
  byId("addBase").disabled = map.extra_base_ids.every(b => b in bases);
  byId("removeBase").disabled = !map.extra_base_ids.includes(selected);
  byId("removeBase").hidden = byId("removeBase").disabled;
  byId("removeBase").textContent = "Rimuovi " + selected;
  table.replaceChildren();
  if (!editor.items.length) {
    const row = table.insertRow();
    const cell = row.insertCell();
    cell.colSpan = 3;
    cell.textContent = "Aggiungi un oggetto al catalogo per assegnare requisiti o premi.";
  }
  for (const item of editor.items) {
    const mode = document.createElement("select");
    mode.setAttribute("aria-label", item + " per entrare in " + selected);
    for (const [value, text] of [["none","Nessuno"],["keep","Richiesto"],["spend","Richiesto e consumato"]]) {
      mode.add(new Option(text, value));
    }
    mode.value = rule.consumed_items.includes(item) ? "spend" : rule.required_items.includes(item) ? "keep" : "none";
    mode.onchange = () => {
      toggleName(rule.required_items, item, mode.value !== "none");
      toggleName(rule.consumed_items, item, mode.value === "spend");
    };
    const row = document.createElement("tr"), entry = document.createElement("td"), reward = document.createElement("td");
    entry.append(mode);
    reward.append(itemCheck("Premio " + item + " alla base " + selected, rule.reward_items.includes(item),
      enabled => toggleName(rule.reward_items, item, enabled)));
    row.append(make("td", item), entry, reward);
    table.append(row);
  }
  byId("finalRules").hidden = selected !== "F";
  const prereqs = byId("prerequisites");
  prereqs.replaceChildren();
  if (selected === "F") {
    for (const base of Object.keys(bases).filter(b => b !== "F")) {
      const label = document.createElement("label");
      label.append(itemCheck(base + " prima di F", editor.final_prerequisites.includes(base),
        enabled => toggleName(editor.final_prerequisites, base, enabled)), base);
      prereqs.append(label);
    }
  }
}

function initEditor() {
  editor = map.editor;
  showCatalog();
  byId("addBase").onclick = () => {
    const id = map.extra_base_ids.find(b => !(b in bases));
    if (!id) return;
    invalidate();
    bases[id] = map.sites.find(s => !Object.values(bases).includes(s));
    editor.rules[id] = {required_items: [], consumed_items: [], reward_items: []};
    selected = id;
    showBases();
  };
  byId("removeBase").onclick = () => {
    if (!map.extra_base_ids.includes(selected)) return;
    invalidate();
    delete bases[selected];
    delete editor.rules[selected];
    toggleName(editor.final_prerequisites, selected, false);
    selected = "F";
    showBases();
  };
  const name = byId("itemName");
  name.oninput = () => name.setCustomValidity("");
  byId("addItem").onclick = () => {
    const item = name.value.trim();
    if (!item || editor.items.includes(item)) {
      name.setCustomValidity(item ? "Oggetto già presente." : "Inserisci il nome dell’oggetto.");
      name.reportValidity();
      name.setCustomValidity("");
      return;
    }
    invalidate();
    editor.items.push(item);
    name.value = "";
    showCatalog();
    showBaseRules();
  };
  name.onkeydown = event => {
    if (event.key === "Enter") { event.preventDefault(); byId("addItem").click(); }
  };
}

function walkPosition(origin, destination, elapsed) {
  const {points, minutes} = roads.get(origin + "/" + destination);
  const lengths = points.slice(1).map((b, i) =>
    Math.abs(b[0] - points[i][0]) + Math.abs(b[1] - points[i][1]));
  let distance = lengths.reduce((a, b) => a + b, 0) * Math.min(1, elapsed / minutes);
  for (let i = 0; i < lengths.length; i++) {
    if (distance <= lengths[i]) {
      const fraction = distance / lengths[i];
      return points[i].map((value, axis) => value + fraction * (points[i + 1][axis] - value));
    }
    distance -= lengths[i];
  }
  return points.at(-1);
}

function drawPatrols(events, minute) {
  const markers = byId("patrols");
  const packs = byId("packs");
  map.patrols.forEach((patrol, i) => {
    const inventory = new Set(lastRun?.starting_items ?? editor.starting_items);
    let point = map.positions[map.start], label = "alla partenza";
    for (const e of events) {
      if (e.time > minute) break;
      if (e.patrol_id !== patrol) continue;
      for (const item of e.spent ?? []) inventory.delete(item);
      for (const item of e.received ?? []) inventory.add(item);
      switch (e.kind) {
        case "move_started":
          point = walkPosition(e.origin, e.destination, minute - e.time);
          label = "in cammino"; break;
        case "arrived": point = map.positions[e.destination]; label = "arrivata"; break;
        case "wait_started": label = "in attesa"; break;
        case "queue_entered": label = "in coda a " + e.base_id; break;
        case "service_started": label = "alla prova " + e.base_id; break;
        case "service_completed": label = "prova " + e.base_id + " conclusa"; break;
        case "patrol_completed": label = "missione conclusa"; break;
        case "patrol_timed_out": label = "tempo scaduto"; break;
      }
    }
    let marker = markers.children[i];
    if (!marker) {
      marker = make("span", patrol);
      marker.className = "patrol";
      markers.append(marker);
    }
    marker.title = patrol + " · " + label;
    place(marker, [point[0] + (i % 2 ? 8 : -8), point[1] + (i < 2 ? -11 : 11)]);
    const row = packs.rows[i] || packs.insertRow();
    if (!row.cells.length) {
      const name = make("th", patrol);
      name.scope = "row";
      row.append(name);
      row.insertCell();
      row.insertCell();
    }
    const inventoryText = Array.from(inventory).sort().join(", ") || "Vuoto";
    if (row.cells[1].textContent !== label) row.cells[1].textContent = label;
    if (row.cells[2].textContent !== inventoryText) row.cells[2].textContent = inventoryText;
  });
  byId("inventories").hidden = false;
}

function showMinute() {
  const game = lastRun.games[Number(byId("replay").value)];
  const minute = Number(byId("minute").value);
  byId("time").textContent = "Minuto " + minute + " / " + game.report.ended_at;
  drawPatrols(game.events, minute);
  const current = game.events.filter(e => e.time === minute);
  byId("events").replaceChildren(...current.map(e => make("li", e.description)));
  if (!current.length) byId("events").append(make("li", "Nessun evento in questo minuto."));
}

function selectReplay(atEnd = false) {
  stop();
  byId("minute").max = lastRun.games[Number(byId("replay").value)].report.ended_at;
  byId("minute").value = atEnd ? byId("minute").max : 0;
  showMinute();
}

function showResults() {
  const number = new Intl.NumberFormat("it-IT", {maximumFractionDigits: 2});
  byId("rows").replaceChildren();
  byId("replay").replaceChildren();
  lastRun.games.forEach(({report}, index) => {
    const name = map.policies[report.policy];
    byId("replay").add(new Option(name, index));
    const row = document.createElement("tr");
    for (const text of [name, report.completed_patrols + " / " + report.total_patrols,
      report.total_queue_wait_time + " min", report.mean_finish_time === null ? "—" : number.format(report.mean_finish_time) + " min",
      number.format(report.elapsed_seconds * 1000) + " ms"]) row.append(make("td", text));
    byId("rows").append(row);
  });
  byId("snapshot").textContent = Object.entries(lastRun.bases).map(([b, s]) => b + " in " + s).join(" · ")
    + " · Scadenza " + lastRun.deadline + " min · Seme " + lastRun.seed + " · Una partita per strategia";
  byId("results").hidden = false;
  byId("resultLink").hidden = false;
  byId("replayPanel").hidden = false;
  byId("liveClock").hidden = true;
  byId("replay").value = lastRun.games.findIndex(game => game.report.policy === byId("livePolicy").value);
  selectReplay(true);
}

function syncLivePolicy() {
  const select = byId("livePolicy");
  const previous = select.value;
  const checked = Array.from(byId("policies").querySelectorAll(":checked"), el => el.value);
  select.replaceChildren(...checked.map(id => new Option(map.policies[id], id)));
  if (checked.includes(previous)) select.value = previous;
  select.disabled = !checked.length;
  byId("run").disabled = !checked.length;
  byId("status").textContent = checked.length ? "" : "Seleziona almeno una strategia.";
}

async function* streamMessages(body) {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  try {
    while (true) {
      const {value, done} = await reader.read();
      buffer += decoder.decode(value, {stream: !done});
      const lines = buffer.split("\n");
      buffer = lines.pop();
      for (const line of lines) if (line) yield JSON.parse(line);
      if (done) break;
    }
    if (buffer) throw Error("Aggiornamento incompleto.");
  } finally {
    reader.releaseLock();
  }
}

// Animate the confirmed turn only. A slower search leaves the map at its last known position.
function animateTurn(events, end, duration) {
  const start = performance.now();
  return new Promise(resolve => {
    function frame(now) {
      const progress = document.hidden ? 1 : Math.min(1, (now - start) / duration);
      drawPatrols(events, end - 1 + progress);
      if (progress === 1) resolve();
      else requestAnimationFrame(frame);
    }
    frame(start);
  });
}

async function run(event) {
  event.preventDefault();
  if (busy) return;
  const policies = Array.from(byId("policies").querySelectorAll(":checked"), input => input.value);
  if (!policies.length) {
    byId("status").textContent = "Seleziona almeno una strategia.";
    return;
  }
  invalidate();
  busy = true;
  const controls = Array.from(document.querySelectorAll("#setup input, #setup select, #setup button, .base-tools button, #markers button")).filter(el => !el.disabled);
  controls.forEach(el => el.disabled = true);
  byId("mapHint").hidden = true;
  byId("status").textContent = "Simulazione in corso…";
  try {
    const deadline = byId("deadline").valueAsNumber, livePolicy = byId("livePolicy").value;
    const response = await fetch("/api/live", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({bases, editor, policies, deadline, live_policy: livePolicy, seed: byId("seed").valueAsNumber})});
    if (!response.ok) throw Error((await response.json()).error || "Esecuzione non riuscita.");
    const clock = byId("liveClock"), events = [];
    const label = "In diretta · " + map.policies[livePolicy] + " · ";
    let frameMs;
    for await (const message of streamMessages(response.body)) {
      if (message.type === "start") {
        frameMs = message.frame_ms;
        clock.hidden = false;
        clock.textContent = label + "Minuto 0 / " + deadline;
        drawPatrols(events, 0);
        byId("map").scrollIntoView({block: "nearest"});
      } else if (message.type === "turn") {
        events.push(...message.events);
        await animateTurn(events, message.minute, frameMs);
        clock.textContent = label + "Minuto " + message.minute + " / " + deadline;
      } else if (message.type === "result") {
        lastRun = message.result;
      }
    }
    if (!lastRun) throw Error("Diretta interrotta. Puoi avviare una nuova partita.");
    showResults();
    byId("status").textContent = "Confronto completato.";
    byId("results").scrollIntoView({block: "nearest"});
  } catch (error) {
    invalidate();
    byId("status").textContent = "Errore. " + error.message;
  } finally {
    controls.forEach(el => el.disabled = false);
    byId("mapHint").hidden = false;
    busy = false;
  }
}

async function init() {
  const response = await fetch("/api/map");
  if (!response.ok) throw Error("Mappa non disponibile.");
  map = await response.json();
  bases = {...map.bases};
  byId("deadline").value = map.deadline;
  byId("rules").textContent = "Pisa · " + map.patrols.length + " pattuglie";
  byId("iterations").textContent = "MCTS usa " + map.iterations + " iterazioni per decisione.";
  prepareRoads();
  initEditor();
  showBases();
  drawMap();
  new ResizeObserver(drawMap).observe(byId("map"));
  for (const [id, name] of Object.entries(map.policies)) {
    const label = document.createElement("label"), check = document.createElement("input");
    check.type = "checkbox"; check.value = id; check.checked = true;
    label.append(check, " " + name);
    byId("policies").append(label);
  }
  syncLivePolicy();
  byId("policies").onchange = syncLivePolicy;
  byId("setup").onsubmit = run;
  byId("setup").oninput = event => {
    if (event.target.id !== "itemName" && event.target.id !== "livePolicy") invalidate();
  };
  byId("seed").oninvalid = event => { event.target.closest("details").open = true; };
  byId("minute").oninput = () => { stop(); showMinute(); };
  byId("replay").onchange = () => selectReplay();
  byId("play").onclick = () => {
    if (timer) { stop(); return; }
    const slider = byId("minute");
    if (slider.valueAsNumber >= Number(slider.max)) slider.value = 0;
    showMinute();
    byId("play").textContent = "Pausa";
    timer = setInterval(() => {
      slider.stepUp();
      showMinute();
      if (slider.valueAsNumber >= Number(slider.max)) stop();
    }, 750);
  };
}
init().catch(error => { byId("status").textContent = "Errore. " + error.message; });
