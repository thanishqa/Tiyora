// After deploying the backend, paste its Render URL in place of ''
const API = ['localhost','127.0.0.1'].includes(location.hostname) ? 'http://localhost:8000' : '';
const NAMES = {bouquets:'Bouquets', frames:'Photo Frames', jewelry:'Jewelry', crafts:'Stationery & Crafts', hampers:'Hampers'};
const $ = id => document.getElementById(id);
const data = f => Object.fromEntries(new FormData(f));

async function api(path, body) {
  if (!API) return null;
  try {
    const r = await fetch(API + path, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)});
    return r.ok ? await r.json() : null;
  } catch { return null; }
}
function add(box, text, cls='tag') {
  const p = document.createElement('p'); p.className = cls; p.textContent = text; box.append(p); return p;
}
const FAIL = 'AI is unavailable right now. Please try again in a minute.';
function show(box, picks, title) {
  box.replaceChildren();
  if (!picks?.length) return add(box, FAIL);
  add(box, title, '');
  picks.forEach(p => add(box, [NAMES[p.id], p.reason, p.idea && 'Idea: ' + p.idea].filter(Boolean).join('\n')));
}
async function busy(form, work) {
  const b = form.querySelector('button'); b.disabled = true;
  try { await work(); } finally { b.disabled = false; }
}

document.querySelectorAll('.card').forEach(c => c.onclick = async () => {
  const id = c.dataset.id;
  $('recs').textContent = 'Finding matching gifts…';
  const r = await api('/api/recommend', {viewed:id});
  show($('recs'), r?.picks, 'Goes well with ' + NAMES[id]);
});

$('finderForm').onsubmit = e => { e.preventDefault(); const f = e.target; busy(f, async () => {
  const q = data(f);
  $('picks').textContent = 'Thinking…';
  const r = await api('/api/finder', q);
  show($('picks'), r?.picks, 'Gift ideas');
}); };

$('msgForm').onsubmit = e => { e.preventDefault(); const f = e.target; busy(f, async () => {
  const q = data(f);
  $('msg').textContent = 'Writing…';
  const r = await api('/api/message', q);
  $('msg').replaceChildren();
  add($('msg'), r?.text || FAIL);
}); };

const history = [];
$('open').onclick = () => { $('chat').hidden = !$('chat').hidden;
  if (!$('log').children.length) add($('log'), 'Hi! Ask me about our gifts or customization.', ''); };
$('chatForm').onsubmit = e => { e.preventDefault(); const f = e.target; busy(f, async () => {
  const q = data(f).q; f.reset();
  add($('log'), 'You: ' + q, ''); history.push({role:'user', content:q});
  const r = await api('/api/chat', {messages:history.slice(-11)});
  const t = r?.text?.replace(/\*\*/g,'').replace(/^\* /gm,'• ').slice(0,800);
  if (!t) { history.pop(); add($('log'), FAIL, ''); return; }
  add($('log'), 'Tiyora: ' + t, ''); history.push({role:'assistant', content:t});
  $('log').scrollTop = $('log').scrollHeight;
}); };

$('orderForm').elements.date.min = new Date().toLocaleDateString('en-CA');
$('photo').onchange = e => { const file = e.target.files[0]; $('preview').hidden = !file;
  if (file) $('preview').src = URL.createObjectURL(file); };
$('orderForm').onsubmit = async e => {
  e.preventDefault();
  const o = {id:'TY' + Date.now().toString(36).toUpperCase(), ...data(e.target)};
  const text = `Tiyora order ${o.id}\nName: ${o.name}\nPhone: ${o.phone}\nProduct: ${o.product}\nDetails: ${o.details}\nNeeded by: ${o.date}` + ($('photo').files[0] ? '\n(I will attach my photo here)' : '');
  const url = 'https://wa.me/917010363633?text=' + encodeURIComponent(text);
  window.open(url, '_blank', 'noopener');  // opened before any await so it isn't blocked
  const box = $('status'); box.replaceChildren();
  add(box, 'Send the message in WhatsApp to place your order. Attach your photo there.');
  const a = document.createElement('a'); a.href = url; a.target = '_blank'; a.textContent = 'Open WhatsApp again'; box.append(a);
  await api('/api/orders', o);
};