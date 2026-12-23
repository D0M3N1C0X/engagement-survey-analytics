// The page's charts, drawn as SVG from the figures on screen. Every value is also in a table on the same page.
const r1 = (x) => Math.round(x * 10) / 10, small = () => innerWidth < 600;
const svg = (W, H, title, esc, body) => `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(title)}">${body}</svg>`;
const text = (x, y, s, cls = "", at = "start") => `<text x="${r1(x)}" y="${r1(y)}" text-anchor="${at}" ${cls ? `class="${cls}"` : ""}>${s}</text>`;
const vgrid = (x, vs, y1, y2, fmt, esc) => vs.map((v) => `<line x1="${r1(x(v))}" x2="${r1(x(v))}" y1="${y1}" y2="${y2}" stroke="var(--line-soft)"/>${text(x(v), y2 + 16, esc(fmt(v)), "", "middle")}`).join("");

// Score of each dimension with its interval: a dot on a band. rows: { label, value, lo, hi, tip, lead }
export function intervals({ rows, fmt, title, esc }) {
  const over = small(), W = over ? 340 : 600, h = over ? 46 : 34, lab = over ? 14 : 200, H = rows.length * h + 28, step = over ? 2 : 1;
  const lo = Math.max(0, Math.floor((Math.min(...rows.map((r) => r.lo)) - 0.02) * 10) / 10), hi = Math.min(1, Math.ceil((Math.max(...rows.map((r) => r.hi)) + 0.02) * 10) / 10);
  const x = (v) => lab + ((v - lo) / (hi - lo)) * (W - lab - (over ? 56 : 66)), end = H - 26, ticks = Array.from({ length: Math.round((hi - lo) * 10) + 1 }, (_, i) => lo + i / 10).filter((_, i) => i % step === 0);
  return svg(W, H, title, esc, vgrid(x, ticks, 0, end, fmt, esc) + rows.map((r, i) => {
    const y = i * h + (over ? 30 : h / 2), c = r.lead ? "var(--ink)" : "var(--main)";
    return `${text(over ? 0 : 0, over ? y - 13 : y + 4, esc(r.label), r.lead ? "lab" : "")}<rect x="${r1(x(r.lo))}" y="${y - 5}" width="${r1(Math.max(2, x(r.hi) - x(r.lo)))}" height="10" rx="5" fill="${r.lead ? "var(--quiet)" : "var(--band)"}"/>
      <circle cx="${r1(x(r.value))}" cy="${y}" r="5" fill="${c}"/>${text(W, y + 4, esc(fmt(r.value)), "lab", "end")}<rect data-tip="${esc(r.tip)}" x="0" y="${r1(y - h / 2)}" width="${W}" height="${h}" fill="transparent"/>`;
  }).join(""));
}

// Importance against score: the top left corner is where to act. On a phone only the topics
// above the average weight are named; the table below names them all. points: { label, x, y, tip, first }
export function quadrant({ points, cx, cy, fmt, title, xName, yName, corner, esc }) {
  const over = small(), W = over ? 340 : 600, H = over ? 320 : 340, L = 44, B = 40, top = Math.max(...points.map((p) => p.y), cy) * 1.18;
  const lo = Math.max(0, Math.min(...points.map((p) => p.x)) - 0.08), hi = Math.min(1, Math.max(...points.map((p) => p.x)) + 0.12);
  const x = (v) => L + ((v - lo) / (hi - lo)) * (W - L - 10), y = (v) => 12 + (1 - v / top) * (H - 12 - B), taken = points.map((p) => ({ y: y(p.y), a: x(p.x) - 8, b: x(p.x) + 8, dot: p }));
  const lines = `<rect x="${L}" y="12" width="${r1(x(cx) - L)}" height="${r1(y(cy) - 12)}" fill="var(--accent-wash)"/><line x1="${r1(x(cx))}" x2="${r1(x(cx))}" y1="12" y2="${H - B}" stroke="var(--line)" stroke-dasharray="4 4"/><line x1="${L}" x2="${W - 10}" y1="${r1(y(cy))}" y2="${r1(y(cy))}" stroke="var(--line)" stroke-dasharray="4 4"/>`;
  const dots = [...points].sort((a, b) => b.y - a.y).map((p) => {
    const px = x(p.x), py = y(p.y), wide = p.label.length * 6.6, right = px + wide + 14 < W;
    const free = [4, 18, -10, 32, -24].find((d) => !taken.some((t) => t.dot !== p && Math.abs(t.y + (t.dot ? 4 : 0) - (py + d)) < 13 && t.a < (right ? px + 12 + wide : px - 12) && t.b > (right ? px + 12 : px - 12 - wide))) ?? 4;
    taken.push({ y: py + free, a: right ? px + 12 : px - 12 - wide, b: right ? px + 12 + wide : px - 12 });
    return `<circle cx="${r1(px)}" cy="${r1(py)}" r="7" fill="var(--${p.first ? "main" : "quiet"})" stroke="var(--surface)" stroke-width="2"/>${over && p.y < cy && !p.first ? "" : text(right ? px + 12 : px - 12, py + free, esc(p.label), p.first ? "lab" : "", right ? "start" : "end")}<circle data-tip="${esc(p.tip)}" cx="${r1(px)}" cy="${r1(py)}" r="16" fill="transparent"/>`;
  }).join("");
  return svg(W, H, title, esc, `${lines}${text(L + 8, 30, esc(corner), "lab")}${text(L, H - 22, esc(fmt(lo)))}${text(W - 10, H - 22, esc(fmt(hi)), "", "end")}${text((L + W) / 2, H - 6, esc(xName), "", "middle")}<text transform="translate(14 ${r1((H - B) / 2 + 6)}) rotate(-90)" text-anchor="middle">${esc(yName)}</text>${dots}`);
}

// Before and after on one line per measure. rows: { label, before, after, moved, tip }
export function pairs({ rows, fmt, delta, title, esc }) {
  const over = small(), W = over ? 340 : 1040, h = over ? 48 : 36, lab = over ? 14 : 230, right = over ? 62 : 120, H = rows.length * h + 28;
  const all = rows.flatMap((r) => [r.before, r.after]), lo = Math.max(0, Math.floor((Math.min(...all) - 0.05) * 10) / 10), hi = Math.min(1, Math.ceil((Math.max(...all) + 0.02) * 10) / 10);
  const x = (v) => lab + ((v - lo) / (hi - lo)) * (W - lab - right), ticks = Array.from({ length: Math.round((hi - lo) * 10) + 1 }, (_, i) => lo + i / 10).filter((_, i) => !over || i % 2 === 0);
  return svg(W, H, title, esc, vgrid(x, ticks, 0, H - 26, fmt, esc) + rows.map((r, i) => {
    const y = i * h + (over ? 32 : h / 2), c = r.moved ? "var(--main)" : "var(--quiet)", a = x(r.before), b = x(r.after);
    return `${text(0, over ? y - 14 : y + 4, esc(r.label), r.lead ? "lab" : "")}<line x1="${r1(a)}" x2="${r1(b)}" y1="${y}" y2="${y}" stroke="${c}" stroke-width="4"/><circle cx="${r1(a)}" cy="${y}" r="5" fill="var(--surface)" stroke="${c}" stroke-width="2.5"/><circle cx="${r1(b)}" cy="${y}" r="7" fill="${c}" stroke="var(--surface)" stroke-width="2"/>${text(W, y + 4, esc(delta(r.after - r.before)), "lab", "end")}<rect data-tip="${esc(r.tip)}" x="0" y="${r1(y - h / 2)}" width="${W}" height="${h}" fill="transparent"/>`;
  }).join(""));
}

// Every team, the first survey across and the second up: on the diagonal nothing changed.
export function cloud({ points, fmt, title, xName, yName, esc }) {
  const W = small() ? 340 : 520, H = W * 0.86, L = 64, B = 42, x = (v) => L + v * (W - L - 22), y = (v) => 12 + (1 - v) * (H - 12 - B), t = [0, 0.25, 0.5, 0.75, 1];
  const mark = { plan: ["main", 6], waiting: ["other", 6] };
  return svg(W, H, title, esc, t.map((v) => `<line x1="${L}" x2="${W - 22}" y1="${r1(y(v))}" y2="${r1(y(v))}" stroke="var(--line-soft)"/>${text(L - 8, y(v) + 4, esc(fmt(v)), "", "end")}`).join("") + vgrid(x, t, 12, H - B, fmt, esc)
    + `<line x1="${x(0)}" y1="${y(0)}" x2="${x(1)}" y2="${y(1)}" stroke="var(--ink-2)" stroke-dasharray="5 4"/>` + [...points].sort((a, b) => (a.role ? 1 : 0) - (b.role ? 1 : 0)).map((p) => {
      const [c, r] = mark[p.role] || ["quiet", 4];
      return `<circle data-tip="${esc(p.tip)}" cx="${r1(x(p.x))}" cy="${r1(y(p.y))}" r="${r}" fill="var(--${c})" ${p.role ? "" : 'fill-opacity=".55"'} stroke="var(--surface)" stroke-width="1"/>`;
    }).join("") + text((L + W) / 2, H - 6, esc(xName), "", "middle") + `<text transform="translate(12 ${r1((H - B) / 2)}) rotate(-90)" text-anchor="middle">${esc(yName)}</text>`);
}

// The plan's teams and the teams compared with them, from one survey to the next. a, b: { label, before, after }
export function slopes({ a, b, names, fmt, title, esc }) {
  const over = small(), W = over ? 340 : 560, H = 270, x1 = over ? 58 : 80, x2 = W - (over ? 58 : 80), all = [a.before, a.after, b.before, b.after], pad = Math.max(0.03, (Math.max(...all) - Math.min(...all)) * 0.25);
  const lo = Math.min(...all) - pad, hi = Math.max(...all) + pad, y = (v) => 16 + (1 - (v - lo) / (hi - lo)) * (H - 56);
  const apart = (p, q) => (Math.abs(y(p) - y(q)) < 16 ? (p >= q ? -8 : 9) : 0);
  const one = (s, o, c, dash) => `<line x1="${x1}" x2="${x2}" y1="${r1(y(s.before))}" y2="${r1(y(s.after))}" stroke="var(--${c})" stroke-width="3.5" ${dash ? 'stroke-dasharray="7 5"' : ""}/><circle cx="${x1}" cy="${r1(y(s.before))}" r="6" fill="var(--${c})" stroke="var(--surface)" stroke-width="2"/><circle cx="${x2}" cy="${r1(y(s.after))}" r="6" fill="var(--${c})" stroke="var(--surface)" stroke-width="2"/>${text(x1 - 12, y(s.before) + 4 + apart(s.before, o.before), esc(fmt(s.before)), "lab", "end")}${text(x2 + 12, y(s.after) + 4 + apart(s.after, o.after), esc(fmt(s.after)), "lab")}`;
  return svg(W, H, title, esc, `<line x1="${x1}" x2="${x1}" y1="8" y2="${H - 34}" class="axis"/><line x1="${x2}" x2="${x2}" y1="8" y2="${H - 34}" class="axis"/>${one(b, { before: a.before + 1e-9, after: a.after }, "other", true)}${one(a, b, "main")}${text(x1, H - 14, esc(names[0]), "", "middle")}${text(x2, H - 14, esc(names[1]), "", "middle")}`);
}

// An effect and its interval around zero.
export function effectBar({ value, lo, hi, fmt, title, esc }) {
  const W = small() ? 340 : 560, H = 74, m = Math.max(Math.abs(lo), Math.abs(hi), 0.05) * 1.15, x = (v) => 10 + ((v + m) / (2 * m)) * (W - 20);
  const keep = (v, s) => Math.min(W - s.length * 3.8, Math.max(s.length * 3.8, x(v)));
  return svg(W, H, title, esc, `<line x1="${r1(x(0))}" x2="${r1(x(0))}" y1="6" y2="50" stroke="var(--ink-2)" stroke-width="1.5"/>${text(x(0), 66, "0", "", "middle")}<rect x="${r1(x(lo))}" y="22" width="${r1(x(hi) - x(lo))}" height="14" rx="7" fill="var(--band)"/><circle cx="${r1(x(value))}" cy="29" r="8" fill="var(--main)" stroke="var(--surface)" stroke-width="2"/>${text(keep(value, fmt(value)), 13, esc(fmt(value)), "lab", "middle")}${Math.abs(x(lo) - x(0)) > 40 ? text(keep(lo, fmt(lo)), 66, esc(fmt(lo)), "", "middle") : ""}${Math.abs(x(hi) - x(0)) > 40 ? text(keep(hi, fmt(hi)), 66, esc(fmt(hi)), "", "middle") : ""}`);
}
