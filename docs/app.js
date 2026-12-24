// The page adds up season totals made by SQL (data.js) and uses the model from Python (predictions.js).
const $ = id => document.getElementById(id);
const number = n => n.toLocaleString("en", { maximumFractionDigits: 2 });
const percent = x => (100 * x).toFixed(1) + "%";

const TEAM_COLOURS = {
  Ferrari: "#d40000", McLaren: "#ff8000", Mercedes: "#00a19b", "Red Bull": "#1e2f6b", Williams: "#1868db",
  Lotus: "#b8963e", "Lotus F1 (2012-15)": "#b8963e", Brabham: "#0b4d2c", Renault: "#f2c500", Benetton: "#38a3d1", Tyrrell: "#1b3f94",
  Alpine: "#e667af", "Aston Martin": "#00665e", Haas: "#8e9296", "Racing Bulls": "#5b7fe0", RB: "#5b7fe0",
  AlphaTauri: "#2b4562", "Kick Sauber": "#35b233", Audi: "#8a1c1c", Cadillac: "#33373b", "Alfa Romeo": "#900020",
};

// Create an element. Plain strings are added as text, never as HTML.
function make(tag, className = "", ...children) {
  const el = document.createElement(tag);
  el.className = className;
  el.append(...children);
  return el;
}
const strip = team => {
  const el = make("span", "strip");
  el.style.background = TEAM_COLOURS[team] ?? "#c3c9ce";
  return el;
};
// Round driver photo with a ring in the team colour. Initials show when there is no free photo.
function face(name, team, size = "") {
  const el = make("span", "face " + size);
  el.style.borderColor = TEAM_COLOURS[team] ?? "#c3c9ce";
  if (PHOTOS[name]) {
    const img = make("img");
    img.src = `drivers/${PHOTOS[name]}.jpg`;
    img.alt = "";
    img.loading = "lazy";
    el.append(img);
  } else {
    el.textContent = name.split(" ").map(word => word[0]).join("").slice(0, 2);
    el.ariaHidden = "true";
  }
  return el;
}
const fill = (id, values) => $(id).replaceChildren(...values.map(v => new Option(v, v)));
const inRange = row => row[0] >= +$("from").value && row[0] <= +$("to").value;

// Add up the season rows: one total per driver or team. Rows arrive newest season first.
function totals(kind) {
  const sum = {};
  for (const [year, name, starts, wins, points, podiums, teams] of DATA[kind].filter(inRange)) {
    const t = sum[name] ??= { name, starts: 0, wins: 0, points: 0, podiums: 0, titles: 0, teams: new Set(), byYear: {} };
    t.starts += starts; t.wins += wins; t.points += points; t.podiums += podiums ?? 0;
    t.byYear[year] = wins;
    teams?.split(",").forEach(team => t.teams.add(team));
  }
  for (const season of DATA.seasons.filter(inRange)) {
    const champion = season[kind === "drivers" ? 2 : 3];
    if (sum[champion]) sum[champion].titles++;
  }
  return Object.values(sum).map(t => ({ ...t, rate: t.starts ? t.wins / t.starts : 0 }));
}

// ---------- Standings ----------
let sortBy = "wins", showAll = false;
const COLUMNS = [["titles", "Titles"], ["starts", "Starts"], ["wins", "Wins"], ["podiums", "Podiums"], ["rate", "Win rate"], ["points", "Points"]];

function showStandings() {
  const drivers = $("kind").value === "drivers";
  const columns = COLUMNS.filter(([key]) => drivers || key !== "podiums");
  if (!columns.some(([key]) => key === sortBy)) sortBy = "wins";
  const list = totals($("kind").value).sort((a, b) => b[sortBy] - a[sortBy] || b.wins - a.wins || b.points - a.points);

  const head = make("tr", "", make("th", "", "Pos"), make("th", "text", drivers ? "Driver" : "Team"));
  if (drivers) head.append(make("th", "text", "Teams"));
  for (const [key, label] of columns) {
    const button = make("button", "", label + (key === sortBy ? " ▼" : ""));
    button.onclick = () => { sortBy = key; showStandings(); };
    const th = make("th", "", button);
    if (key === sortBy) th.ariaSort = "descending";
    head.append(th);
  }
  const body = make("tbody", "", ...list.slice(0, showAll ? list.length : 20).map((t, i) => {
    const teams = [...t.teams];
    const name = make("th", "text", drivers ? face(t.name, teams[0]) : strip(t.name), t.name);
    name.scope = "row";
    const tr = make("tr", "", make("td", "", String(i + 1)), name);
    if (drivers) tr.append(make("td", "text teams", teams.slice(0, 4).join(", ") + (teams.length > 4 ? ` +${teams.length - 4}` : "")));
    tr.append(...columns.map(([key]) => make("td", "", key === "rate" ? percent(t.rate) : number(t[key]))));
    return tr;
  }));
  $("standingsTable").replaceChildren(make("thead", "", head), body);
  $("standingsTitle").textContent = `${drivers ? "Driver" : "Team"} records, ${rangeText()}`;
  $("more").hidden = list.length <= 20;
  $("more").textContent = showAll ? "Show top 20" : `Show all ${number(list.length)}`;
}

const rangeText = () => $("from").value === $("to").value ? $("from").value : `${$("from").value}–${$("to").value}`;

// ---------- Compare ----------
function showCompare() {
  const list = totals($("kind").value);
  const pair = ["one", "two"].map(id => list.find(t => t.name === $(id).value));
  const rows = COLUMNS.filter(([key]) => key !== "podiums" || $("kind").value === "drivers");
  $("compareTable").replaceChildren(
    make("thead", "", make("tr", "", make("th", "text", ""), ...pair.map(t => make("th", "", ...($("kind").value === "drivers" ? [face(t.name, [...t.teams][0], "big")] : []), t.name)))),
    make("tbody", "", ...rows.map(([key, label]) => make("tr", "", make("th", "text", label),
      ...pair.map(t => make("td", "", key === "rate" ? percent(t.rate) : number(t[key])))))));

  // Line chart: one point per season, with a gap where a driver did not race.
  const raced = pair.flatMap(t => Object.keys(t.byYear)), firstYear = Math.min(...raced), lastYear = Math.max(...raced);
  const years = DATA.seasons.map(s => s[0]).filter(v => v >= firstYear && v <= lastYear);
  const max = Math.max(4, ...pair.flatMap(t => Object.values(t.byYear)));
  const x = year => 30 + (years.length > 1 ? (year - years[0]) / (years.at(-1) - years[0]) : .5) * 950;
  const y = wins => 220 - wins / max * 200;
  let svg = "";
  for (const w of [0, Math.round(max / 2), max]) svg += `<path d="M30 ${y(w)}H980" stroke="#d9dde0"/><text x="22" y="${y(w) + 4}" text-anchor="end">${w}</text>`;
  const step = Math.ceil(years.length / 12);
  years.filter((_, i) => i % step === 0).forEach(v => svg += `<text x="${x(v)}" y="242" text-anchor="middle">${v}</text>`);
  pair.forEach((t, i) => {
    const colour = `var(--${["accent", "second"][i]})`;
    let path = "";
    for (const v of years) if (v in t.byYear) {
      path += `${v - 1 in t.byYear && v > years[0] ? "L" : "M"}${x(v)} ${y(t.byYear[v])}`;
      svg += `<circle cx="${x(v)}" cy="${y(t.byYear[v])}" r="3.5" fill="${colour}"><title>${v}: ${t.byYear[v]} wins</title></circle>`;
    }
    svg += `<path d="${path}" fill="none" stroke="${colour}" stroke-width="2" pathLength="1" class="draw"/>`;
  });
  $("chart").innerHTML = `<svg viewBox="0 0 1000 250" role="img" aria-label="Wins per season for the two selected">${svg}</svg>`; // numbers only
}

function fillCompare() {
  const list = totals($("kind").value).sort((a, b) => b.wins - a.wins || b.points - a.points);
  const old = [$("one").value, $("two").value], names = list.map(t => t.name);
  const first = names.includes(old[0]) ? old[0] : names[0];
  const second = names.includes(old[1]) && old[1] !== first ? old[1] : names.find(n => n !== first);
  names.sort((a, b) => a.localeCompare(b));
  fill("one", names); fill("two", names);
  $("one").value = first; $("two").value = second;
  showCompare();
}

// ---------- Starting grid ----------
function showGrid() {
  const grid = Array.from({ length: 20 }, () => ({ starts: 0, wins: 0 }));
  for (const [, place, starts, wins] of DATA.grid.filter(inRange)) if (place <= 20) {
    grid[place - 1].starts += starts; grid[place - 1].wins += wins;
  }
  const rates = grid.map(g => g.starts ? g.wins / g.starts : 0), max = Math.max(...rates);
  $("gridChart").replaceChildren(...grid.map((g, i) => {
    const bar = make("i");
    bar.style.height = rates[i] / max * 280 + "px";
    bar.style.animationDelay = i * 35 + "ms";
    const column = make("div", "", percent(rates[i]), bar, make("b", "", String(i + 1)));
    column.title = `Position ${i + 1}: ${g.wins} wins from ${number(g.starts)} starts`;
    return column;
  }));
}

// ---------- Predictions ----------
// Logistic regression: add up weight x value, then squeeze the total to between 0 and 1.
function chance(target, grid, driverForm, teamForm) {
  const [start, wGrid, wDriver, wTeam] = PREDICTIONS.models[target];
  return 1 / (1 + Math.exp(-(start + wGrid * Math.log(grid) + wDriver * driverForm + wTeam * teamForm)));
}

function showChance() {
  const [name, team, driverForm, teamForm] = PREDICTIONS.current.find(d => d[0] === $("pDriver").value);
  const grid = +$("pGrid").value;
  $("pFace").replaceChildren(face(name, team, "big"));
  $("pWin").textContent = percent(chance("win", grid, driverForm, teamForm));
  $("pPodium").textContent = percent(chance("podium", grid, driverForm, teamForm));
  $("pNote").textContent = `Based on the starting position and results from the last five races of 2026. ${name} averaged ${driverForm.toFixed(1)} and ${team} averaged ${teamForm.toFixed(1)}, where lower is better and a retirement counts as 20th.`;
}

const teamOf = Object.fromEntries(PREDICTIONS.current.map(d => [d[0], d[1]]));

function showRaces() {
  const races = PREDICTIONS.races.filter(r => r[0] === +$("pYear").value);
  let correct = 0;
  const rows = races.map(([, round, name, , predicted, actual, layout]) => {
    const picks = predicted.map(([driver, p]) => {
      const hit = actual.includes(driver);
      correct += hit;
      return make("td", "text " + (hit ? "hit" : "miss"), face(driver, teamOf[driver]), `${hit ? "✓" : "✗"} ${driver} ${Math.round(100 * p)}%`);
    });
    const track = make("img", "track");
    track.src = `tracks/${layout}.svg`;
    track.alt = "";
    track.loading = "lazy";
    return make("tr", "", make("td", "", String(round)), make("th", "text", track, name), ...picks, make("td", "text teams", actual.join(", ")));
  });
  const head = make("tr", "", make("th", "", "Round"), make("th", "text", "Grand Prix"));
  const picksHead = make("th", "text", "Predicted podium, with chance");
  picksHead.colSpan = 3;
  head.append(picksHead, make("th", "text", "Actual podium"));
  $("races").replaceChildren(make("thead", "", head), make("tbody", "", ...rows));
  $("pSummary").textContent = `${correct} of ${races.length * 3} podium places predicted correctly`;
}

function setUpPredictions() {
  const { accuracy, calibration, races, current } = PREDICTIONS;
  fill("pDriver", current.map(d => d[0]));
  fill("pGrid", Array.from({ length: 22 }, (_, i) => i + 1));
  fill("pYear", [...new Set(races.map(r => r[0]))].reverse());
  $("pDriver").onchange = $("pGrid").onchange = showChance;
  $("pYear").onchange = showRaces;
  const row = (label, a, b) => make("tr", "", make("th", "text", label), make("td", "", a + "%"), make("td", "", b + "%"));
  $("accuracy").replaceChildren(
    make("thead", "", make("tr", "", make("th", "text", "Correct picks"), make("th", "", "Model"), make("th", "", "Starting grid only"))),
    make("tbody", "", row("Podium places", accuracy.model_podium, accuracy.grid_podium), row("Race winner", accuracy.model_win, accuracy.grid_win)));
  const [said, happened] = calibration.at(-1);
  $("reliability").textContent = `Trained on 2014–2023 and tested on ${races.length} later races it had not seen. "Starting grid only" simply picks whoever starts at the front, which is a hard guess to beat. When the model gave a podium chance above 70% (${Math.round(100 * said)}% on average), it happened ${Math.round(100 * happened)}% of the time. It does not know about weather, crashes, tyres or strategy.`;
  showChance(); showRaces();
}

// ---------- Page ----------
function update() {
  const races = DATA.seasons.filter(inRange).reduce((n, s) => n + s[1], 0);
  const winners = totals("drivers").filter(d => d.wins).length;
  $("summary").textContent = `${number(races)} races, ${winners} winning drivers`;
  showStandings(); fillCompare(); showGrid();
}

function showView() {
  const views = ["standings", "compare", "grid", "predictions"];
  const view = views.includes(location.hash.slice(1)) ? location.hash.slice(1) : "standings";
  views.forEach(v => $("view-" + v).hidden = v !== view);
  $("filters").hidden = view === "predictions";
  $("kindLabel").hidden = view === "grid";
  document.querySelectorAll("nav a").forEach(a => a.hash === "#" + view ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
}

const years = DATA.seasons.map(s => s[0]);
fill("from", years); fill("to", years);
$("to").value = years.at(-1);
// If the range is backwards, move the other end to match.
$("from").onchange = () => { if (+$("from").value > +$("to").value) $("to").value = $("from").value; update(); };
$("to").onchange = () => { if (+$("from").value > +$("to").value) $("from").value = $("to").value; update(); };
$("kind").onchange = update;
$("more").onclick = () => { showAll = !showAll; showStandings(); };
$("one").onchange = $("two").onchange = showCompare;
window.onhashchange = showView;
setUpPredictions(); update(); showView();
