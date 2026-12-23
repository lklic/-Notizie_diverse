/* Reader v2: IIIF deep zoom with word-level linking to the transcription.
   data/pages.json       leaf metadata, translation, notes, entities (first edition)
   data/edition/NNN.json new multi-reader edition: lines, words with image boxes and certainty */
Site.chrome('read.html');

let PAGES = [], BYIMG = {}, viewer = null, cur = null, ED = null, svg = null;
let mode = localStorage.getItem('rd.mode') || 'edition';
let ov = localStorage.getItem('rd.ov') || 'hover';
let GLOSS = {};
const $ = id => document.getElementById(id);
const NS = 'http://www.w3.org/2000/svg';
const READER_NAMES = { fable: 'Fable 5.2', astra: 'GPT-6.3 Astra', htr: 'HTR' };
const STATUS_TXT = {
  agreed: 'both readers agree', adjudicated: 'readers disagreed — resolved against the image',
  new: 'readers disagreed — new reading', doubtful: 'uncertain reading'
};

(async () => {
  PAGES = await Site.data('pages');
  PAGES.forEach(p => BYIMG[p.image] = p);
  try { GLOSS = await Site.data('glossary'); } catch (e) { GLOSS = {}; }

  $('thumbs').innerHTML = PAGES.map(p =>
    `<img data-img="${p.image}" src="img/thumbs/${p.image}.jpg" title="Image ${p.image}${p.folio ? ' · f. ' + p.folio : ''}" loading="lazy">`).join('');
  $('thumbs').addEventListener('click', e => { if (e.target.dataset.img) go(e.target.dataset.img); });
  $('jump').innerHTML = PAGES.map(p =>
    `<option value="${p.image}">Image ${p.image}${p.folio ? ' — f. ' + p.folio : ''} · ${truncate(p.topic, 42)}</option>`).join('');
  $('jump').addEventListener('change', e => go(e.target.value));

  viewer = OpenSeadragon({
    id: 'osd',
    prefixUrl: 'https://cdn.jsdelivr.net/npm/openseadragon@4.1.0/build/openseadragon/images/',
    showNavigator: true, navigatorPosition: 'BOTTOM_LEFT',
    showRotationControl: true, gestureSettingsMouse: { clickToZoom: false },
    animationTime: 0.5, blendTime: 0.1, maxZoomPixelRatio: 2.5,
    visibilityRatio: 0.7, minZoomImageRatio: 0.8,
  });
  viewer.addHandler('open', addOverlay);

  $('prev').onclick = () => step(-1);
  $('next').onclick = () => step(1);
  segInit('modeSeg', 'mode', mode, v => { mode = v; localStorage.setItem('rd.mode', v); renderText(); });
  segInit('overlayMode', 'ov', ov, v => { ov = v; localStorage.setItem('rd.ov', v); applyOv(); });
  applyOv();
  document.addEventListener('keydown', e => {
    if (e.target.tagName === 'SELECT' || e.target.tagName === 'INPUT') return;
    if (e.key === 'ArrowLeft') step(-1); if (e.key === 'ArrowRight') step(1);
  });

  const start = Site.qs('p') ? Site.pad(+Site.qs('p')) : PAGES[0].image;
  go(BYIMG[start] ? start : PAGES[0].image);
})();

function segInit(id, key, val, cb) {
  const bs = document.querySelectorAll(`#${id} button`);
  bs.forEach(b => {
    b.classList.toggle('on', b.dataset[key] === val);
    b.onclick = () => { bs.forEach(x => x.classList.toggle('on', x === b)); cb(b.dataset[key]); };
  });
}
function applyOv() {
  const w = document.querySelector('.viewer-wrap');
  ['off', 'hover', 'words', 'certainty'].forEach(k => w.classList.toggle('ov-' + k, ov === k));
  $('legend').hidden = ov !== 'certainty';
}

function step(d) {
  const i = PAGES.findIndex(p => p.image === cur);
  go(PAGES[Math.min(PAGES.length - 1, Math.max(0, i + d))].image);
}

async function go(img) {
  cur = img; ED = null;
  $('jump').value = img;
  history.replaceState(null, '', `read.html?p=${+img}`);
  document.querySelectorAll('#thumbs img').forEach(t => t.classList.toggle('on', t.dataset.img === img));
  const t = document.querySelector(`#thumbs img[data-img="${img}"]`);
  if (t) t.scrollIntoView({ inline: 'center', block: 'nearest', behavior: 'smooth' });
  ED = await fetch(`data/edition/${img}.json`).then(r => r.ok ? r.json() : null).catch(() => null);
  if (cur !== img) return;
  try { viewer.open(await Site.iiifTileSource(img)); }
  catch (err) { viewer.open({ type: 'image', url: `img/pages/${img}.jpg` }); }
  renderText();
  $('content').scrollTop = 0;
  $('hint').style.opacity = ED ? 1 : 0;
}

/* ---------------- overlay ---------------- */
function addOverlay() {
  if (!ED) return;
  const W = ED.width, H = ED.height;
  svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('class', 'wovl'); svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svg.setAttribute('preserveAspectRatio', 'none');
  ED.lines.forEach((l, li) => {
    const pl = document.createElementNS(NS, 'polygon');
    pl.setAttribute('points', l.poly.map(p => p.join(',')).join(' '));
    pl.setAttribute('class', 'ln'); pl.dataset.l = li; svg.appendChild(pl);
    l.words.forEach((w, wi) => {
      if (!w.b) return;
      const r = document.createElementNS(NS, 'rect');
      r.setAttribute('x', w.b[0]); r.setAttribute('y', w.b[1]);
      r.setAttribute('width', Math.max(4, w.b[2] - w.b[0])); r.setAttribute('height', w.b[3] - w.b[1]);
      r.setAttribute('rx', 8); r.setAttribute('class', 'w ' + w.s);
      r.dataset.l = li; r.dataset.w = wi; svg.appendChild(r);
    });
  });
  svg.addEventListener('mouseover', e => { const d = e.target.dataset; if (d.w != null) hot(+d.l, +d.w, e, 'img'); });
  svg.addEventListener('mousemove', e => placeTip(e));
  svg.addEventListener('mouseout', e => { if (e.target.dataset.w != null) cool(); });
  viewer.addOverlay({ element: svg, location: new OpenSeadragon.Rect(0, 0, 1, H / W) });
}

let HOT = null;
function hot(li, wi, ev, from) {
  cool();
  HOT = [li, wi];
  const l = ED.lines[li];
  document.querySelectorAll(`svg.wovl [data-l="${li}"]`).forEach(x => {
    if (x.classList.contains('ln') || +x.dataset.w === wi) x.classList.add('hot');
  });
  document.querySelectorAll(`.eline[data-li="${li}"], .il[data-li="${li}"]`).forEach(x => x.classList.add('hot'));
  document.querySelectorAll(`.wd[data-li="${li}"][data-wi="${wi}"]`).forEach(x => x.classList.add('hot'));
  if (from === 'img') {
    const tx = document.querySelector(`.wd[data-li="${li}"][data-wi="${wi}"]`);
    if (tx) { const pane = $('content').parentElement, r = tx.getBoundingClientRect(), pr = pane.getBoundingClientRect();
      if (r.top < pr.top + 50 || r.bottom > pr.bottom - 20) tx.scrollIntoView({ block: 'center', behavior: 'smooth' }); }
    showTip(l, wi, ev);
  }
  $('hint').style.opacity = 0;
}
function cool() {
  HOT = null;
  document.querySelectorAll('.hot').forEach(x => x.classList.remove('hot'));
  $('tip').hidden = true;
}

function showTip(l, wi, ev) {
  const w = l.words[wi], tip = $('tip');
  const ctx = l.words.map((x, i) => i === wi ? `<b>${Site.esc(x.t)}</b>` : Site.esc(x.t)).join(' ');
  const alts = Object.entries(w.alt || {}).map(([r, a]) =>
    `<div><span>${READER_NAMES[r] || r}</span><span>${a ? Site.esc(a) : '<i class="faint">— nothing —</i>'}</span></div>`).join('');
  const g = gloss(w.t);
  const why = w.s !== 'agreed' ? reason(l, w.t) : '';
  tip.innerHTML = `<div class="big">${Site.esc(w.t)}</div>
    <div class="meta">line ${l.n}<span class="badge ${w.s}">${w.s}</span></div>
    ${g ? `<div class="gloss">${Site.esc(g)}</div>` : ''}
    <div class="ctx">${ctx}</div>
    ${why ? `<div class="why"><span>why this reading</span>${Site.esc(why)}</div>` : ''}
    ${alts ? `<div class="alts"><div class="faint" style="font-size:.74rem">other reader${Object.keys(w.alt).length > 1 ? 's' : ''} saw:</div>${alts}</div>` : ''}`;
  tip.hidden = false; placeTip(ev);
}
function reason(l, t) {
  const n = s => s.toLowerCase().replace(/\(\?\)/g, '').replace(/[()\[\]'’.,;:]/g, '');
  const k = n(t); if (!k || !l.why) return '';
  const d = l.why.find(d => n(d.c).split(/\s+/).includes(k)) || l.why.find(d => n(d.c).includes(k));
  if (!d) return '';
  return d.y.length > 260 ? d.y.slice(0, 257) + '…' : d.y;
}
function placeTip(e) {
  const tip = $('tip'); if (tip.hidden || !e) return;
  const pad = 18, W = innerWidth, H = innerHeight, r = tip.getBoundingClientRect();
  let x = e.clientX + pad, y = e.clientY + pad;
  if (x + r.width > W - 8) x = e.clientX - r.width - pad;
  if (y + r.height > H - 8) y = e.clientY - r.height - pad;
  tip.style.left = x + 'px'; tip.style.top = y + 'px';
}
function gloss(t) {
  const k = t.toLowerCase().replace(/\(\?\)/g, '').replace(/[()\[\]'’.,;:]/g, '');
  return GLOSS[k] || '';
}

function zoomToLine(li) {
  const l = ED.lines[li], W = ED.width;
  const [x0, y0, x1, y1] = l.bbox, padx = (x1 - x0) * .08 + 80, pady = (y1 - y0) * 1.6 + 80;
  viewer.viewport.fitBoundsWithConstraints(new OpenSeadragon.Rect((x0 - padx) / W, (y0 - pady) / W, (x1 - x0 + 2 * padx) / W, (y1 - y0 + 2 * pady) / W));
}

/* ---------------- text pane ---------------- */
function renderText() {
  const p = BYIMG[cur]; if (!p) return;
  const folio = p.folio ? `<span class="folio-tag">f. ${Site.esc(p.folio)}</span>` : '';
  let html = `<div class="edhead">${secPill(p.section)}<span class="folio-tag">Image ${p.image}</span>${folio}</div>
    <h2 style="margin:.3em 0 .1em">${Site.esc(p.topic || 'Leaf ' + p.image)}</h2>`;
  if (p.is_blank && !(ED && ED.lines.length)) {
    $('content').innerHTML = html + `<div class="note-card">This leaf carries no text. ${Site.esc(p.layout_note || '')}</div>`; return;
  }
  if (!ED) { $('content').innerHTML = html + legacy(p); return; }
  html += stageBar();
  if (mode === 'edition') html += editionHTML();
  else if (mode === 'interlinear') html += interlinearHTML();
  else if (mode === 'readers') html += readersHTML();
  else html += translationHTML(p);
  $('content').innerHTML = html;
  wireText();
}

function stageBar() {
  const c = { agreed: 0, adjudicated: 0, new: 0, doubtful: 0 }; let n = 0;
  ED.lines.forEach(l => l.words.forEach(w => { c[w.s] = (c[w.s] || 0) + 1; n++; }));
  const pc = k => (100 * c[k] / Math.max(1, n));
  const stage = ED.stage.startsWith('reading') ? 'first independent reading — not yet adjudicated'
    : ED.stage === 'adjudication' ? 'adjudicated — a few lines still await the arbiter'
    : ED.stage === 'consensus' ? 'settled: two blind readings, two adjudications, arbiter' : 'final: settled and reviewed with whole-book evidence';
  return `<div class="stagebar" title="${n} words">${stage}
    <span class="meter"><i style="width:${pc('agreed')}%;background:var(--teal)"></i><i style="width:${pc('adjudicated') + pc('new')}%;background:#c9a227"></i><i style="width:${pc('doubtful')}%;background:var(--crimson)"></i></span>
    ${Math.round(pc('agreed'))}% agreed · ${Math.round(pc('doubtful'))}% doubtful</div>`;
}

function wordsHTML(l, li) {
  return l.words.map((w, wi) => `<span class="wd ${w.s}" data-li="${li}" data-wi="${wi}">${fmtWord(w.t)}</span>`).join(' ');
}
function fmtWord(t) {   // expansions in round brackets shown faint, (?) as a small mark
  return Site.esc(t).replace(/\(\?\)/g, '<sup class="faint">?</sup>').replace(/\(([^)?]+)\)/g, '<span class="ex">$1</span>');
}

function editionHTML() {
  return `<div class="edlines cert">` + ED.lines.map((l, li) =>
    `<div class="eline${l.fragment ? ' frag' : ''}" data-li="${li}"><span class="no" data-zoom="${li}" title="zoom to line">${l.n}</span>
      <span class="tx">${wordsHTML(l, li) || '<span class="faint">—</span>'}</span>
      ${l.note ? `<span class="lnote">${Site.esc(l.note)}</span>` : ''}</div>`).join('') + `</div>`;
}

function interlinearHTML() {
  const W = ED.width, H = ED.height;
  return `<p class="method-note">Each line of the leaf, cut from the facsimile, above its transcription. Hover a word to find it in the strip and on the page.</p>` +
    ED.lines.filter(l => !l.fragment || l.text).map(l => {
      const li = ED.lines.indexOf(l);
      const [x0, y0, x1, y1] = l.bbox, px = 40, py = 30;
      const bx = Math.max(0, x0 - px), by = Math.max(0, y0 - py), bw = Math.min(W, x1 + px) - bx, bh = Math.min(H, y1 + py) - by;
      const style = `width:${Math.round(bw * 1400 / W * 1.05)}px; max-width:100%; aspect-ratio:${bw}/${bh}; background-image:url(img/pages/${cur}.jpg); background-size:${100 * W / bw}% auto;` +
        `background-position:${W === bw ? 0 : 100 * bx / (W - bw)}% ${H === bh ? 0 : 100 * by / (H - bh)}%`;
      return `<div class="il" data-li="${li}"><div class="strip" style="${style}" data-zoom="${li}" title="zoom the facsimile to this line"></div>
        <div class="tx"><span class="no">${l.n}</span> ${wordsHTML(l, li)}</div></div>`;
    }).join('');
}

function readersHTML() {
  const rs = [...ED.readers, 'htr'];
  return `<p class="method-note">Every line was read twice, blind and independently, by two different AI models
    (${ED.readers.map(r => READER_NAMES[r] || r).join(' and ')}) from full-resolution line images; a machine HTR engine (CATMuS Medieval) gives a third, raw opinion.
    Disagreements are resolved against zoomed crops of the ink. Highlighted: words where a reader differs from the edition.</p>
    <table class="rdtab">` + ED.lines.map((l, li) => {
      const fin = `<tr class="final first" data-li="${li}"><td class="who">${l.n} · edition</td><td>${wordsHTML(l, li)}</td></tr>`;
      return fin + rs.map(r => {
        const t = l.readings[r] || '';
        if (!t) return '';
        return `<tr class="${r === 'htr' ? 'htr' : ''}"><td class="who">${READER_NAMES[r] || r}</td><td>${r === 'htr' ? Site.esc(t) : diffMark(l, t)}</td></tr>`;
      }).join('');
    }).join('') + `</table>`;
}
function diffMark(l, t) {
  const norm = s => s.toLowerCase().replace(/\(\?\)/g, '').replace(/[()\[\]{}'’.,;:\\/·]/g, '').replace(/v/g, 'u').replace(/j|y/g, 'i').replace(/(.)\1+/g, '$1');
  const fin = new Set(l.words.map(w => norm(w.t)));
  return t.split(/\s+/).map(w => fin.has(norm(w)) ? Site.esc(w) : `<span class="df">${Site.esc(w)}</span>`).join(' ');
}

function translationHTML(p) {
  const lineTr = ED.lines.some(l => l.translation);
  let h = '';
  if (lineTr) {
    h += `<div class="edlines">` + ED.lines.filter(l => l.translation).map(l =>
      `<div class="eline" data-li="${ED.lines.indexOf(l)}"><span class="no" data-zoom="${ED.lines.indexOf(l)}">${l.n}</span><span class="tx">${Site.esc(l.translation)}</span></div>`).join('') + `</div>`;
  } else {
    h += `<p class="method-note">The English translation below belongs to the first edition (2025) and will be redone from the new reading.</p>
      <div class="transl">${marked.parse(p.translation_md || '*No translation.*')}</div>`;
  }
  if (p.interpretive_note) h += `<div class="note-card"><strong>Note.</strong> ${Site.esc(p.interpretive_note)}</div>`;
  return h + entityBlock(p.entities);
}

function wireText() {
  const c = $('content');
  c.querySelectorAll('.wd').forEach(s => {
    s.onmouseenter = () => hot(+s.dataset.li, +s.dataset.wi, null, 'txt');
    s.onmouseleave = cool;
    s.onclick = () => zoomToLine(+s.dataset.li);
  });
  c.querySelectorAll('[data-zoom]').forEach(s => s.onclick = () => zoomToLine(+s.dataset.zoom));
  c.querySelectorAll('.eline').forEach(s => {
    s.onmouseenter = () => { if (!HOT) document.querySelectorAll(`svg.wovl .ln[data-l="${s.dataset.li}"]`).forEach(x => x.classList.add('hot')); };
    s.onmouseleave = () => { if (!HOT) document.querySelectorAll('svg.wovl .ln.hot').forEach(x => x.classList.remove('hot')); };
  });
}

/* ---------------- first-edition fallback ---------------- */
function legacy(p) {
  return `<div class="md-block"><div class="eyebrow">Diplomatic transcription (first edition)</div><div class="dipl">${marked.parse(p.transcription_md || '')}</div></div>
    <hr class="rule"><div class="md-block"><div class="eyebrow">English translation</div><div class="transl">${marked.parse(p.translation_md || '')}</div></div>` + entityBlock(p.entities);
}

function entityBlock(en) {
  if (!en) return '';
  let out = '<div class="entitybox">';
  if (en.places && en.places.length) {
    const seen = new Set();
    out += `<h4>Places</h4><div class="chips">` + en.places.map(pl => {
      const name = pl.modern || pl.normalized || pl.original;
      if (seen.has(name)) return ''; seen.add(name);
      return `<a class="chip" href="map.html?place=${encodeURIComponent(name)}">${Site.esc(name)}</a>`;
    }).join('') + `</div>`;
  }
  if (en.commodities && en.commodities.length) {
    const seen = new Set();
    out += `<h4 style="margin-top:16px">Goods</h4><div class="chips">` + en.commodities.map(c => {
      const name = c.english || c.original;
      if (seen.has(name.toLowerCase())) return ''; seen.add(name.toLowerCase());
      return `<a class="chip" href="explore.html?commodity=${encodeURIComponent(name.toLowerCase())}"><span class="cat-dot" style="background:${Site.catColor(c.category)}"></span>${Site.esc(name)}</a>`;
    }).join('') + `</div>`;
  }
  return out + '</div>';
}

function secPill(key) {
  const labels = { 'front-matter': 'Front matter', 'wool-gazetteer': 'Wool', 'spice-gazetteer': 'Spices', 'ragguagli': 'Ragguagli', 'cloth-dye': 'Cloth & dye', 'coinage-assay': 'Coinage', 'metrology-cambio': 'Metrology & cambio', 'regional-survey': 'Regional survey', 'fairs-usances': 'Fairs & usances', 'statute': 'Statute', 'maritime-galley': 'Galley', 'blank-binding': 'Blank / binding', 'other': 'Other' };
  return key ? `<span class="sectionbar" style="background:${Site.secColor(key)}">${labels[key] || key}</span>` : '';
}
function truncate(s, n) { s = s || ''; return s.length > n ? s.slice(0, n - 1) + '…' : s; }
