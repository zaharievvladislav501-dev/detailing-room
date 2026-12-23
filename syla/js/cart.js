// Количка, отстъпка за комплект и поръчка.
import { PRODUCTS, SETS, SHOP } from './config.js';
const $ = s => document.querySelector(s), KEY = 'syla-cart-v1';
let lines = [], size = 'M', hooks = { onBuy() {}, onChange() {} };
try { lines = JSON.parse(localStorage.getItem(KEY) || '[]').filter(l => PRODUCTS[l.id] && SHOP.sizes.includes(l.size)).slice(0, 20); } catch { lines = []; }
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(lines)); } catch { /* частен режим */ } };

export function totals() {
  const n = id => lines.filter(l => l.id === id).length, sum = lines.reduce((s, l) => s + PRODUCTS[l.id].price, 0);
  const bundles = Object.values(SETS).reduce((s, x) => s + Math.min(...x.items.map(n)), 0), off = bundles * SHOP.bundleDiscount; return { sum, bundles, off, total: sum - off, count: lines.length };
}
export const currentSize = () => size;
export const pieces = () => lines.slice(-5).map(l => l.id);
export function setSize(s) { size = s; document.querySelectorAll(`.sizes input[value="${s}"]`).forEach(r => { r.checked = true; }); document.querySelectorAll('[data-sizeof]').forEach(e => e.textContent = s); }
export function add(ids, quiet) { ids.forEach(id => lines.push({ id, size })); $('#done').hidden = true; $('#order').hidden = false; changed(); if (!quiet) hooks.onBuy(ids, size); }
function changed() { save(); render(); hooks.onChange(totals()); }

function render() {
  const t = totals(); document.querySelectorAll('[data-count]').forEach(e => { e.textContent = t.count; e.hidden = !t.count; });
  $('#lines').replaceChildren(...lines.map((l, i) => {
    const p = PRODUCTS[l.id], li = document.createElement('li'); li.innerHTML = `<img src="img/th_${p.front}.webp" alt=""><div><b>${p.name}</b><label>Размер <select aria-label="Размер на ${p.name.toLowerCase()}">${SHOP.sizes.map(s => `<option${s === l.size ? ' selected' : ''}>${s}</option>`).join('')}</select></label></div><span>${p.price} €</span><button type="button" class="x" aria-label="Махни ${p.name.toLowerCase()}">Махни</button>`;
    li.querySelector('select').onchange = e => { l.size = e.target.value; save(); }; li.querySelector('.x').onclick = () => { lines.splice(i, 1); changed(); }; return li;
  }));
  $('#empty').hidden = !!t.count; $('#form').hidden = !t.count; $('#sums').hidden = !t.count; $('#off-row').hidden = !t.off; $('#sum').textContent = t.sum + ' €'; $('#off').textContent = '−' + t.off + ' €'; $('#off-name').textContent = t.bundles > 1 ? `Отстъпка за ${t.bundles} комплекта` : 'Отстъпка за комплект'; $('#total').textContent = t.total + ' €'; $('#pay').textContent = `Поръчай за ${t.total} €`;
}

const rules = { 'c-name': v => v.trim().length > 2 || 'Напиши име и фамилия.', 'c-phone': v => /^[+\d][\d\s()-]{7,}$/.test(v.trim()) || 'Напиши телефон, например 0888 123 456.', 'c-mail': v => /^\S+@\S+\.\S{2,}$/.test(v.trim()) || 'Напиши валиден имейл.', 'c-city': v => v.trim().length > 1 || 'Напиши град.', 'c-addr': v => v.trim().length > 3 || 'Напиши адрес или офис на куриер.' };
function check(id) { const el = document.getElementById(id), r = rules[id](el.value), e = document.getElementById(id + '-e'); e.textContent = r === true ? '' : r; el.setAttribute('aria-invalid', r !== true); return r === true; }

async function submit(e) {
  e.preventDefault(); const bad = Object.keys(rules).filter(id => !check(id)); if (bad.length) { document.getElementById(bad[0]).focus(); return; } if (!lines.length) return;
  const f = new FormData(e.target), t = totals(), id = 'SYLA-' + Date.now().toString(36).slice(-6).toUpperCase(), btn = $('#pay'); const order = { id, items: lines.map(l => ({ ...l, name: PRODUCTS[l.id].name, price: PRODUCTS[l.id].price })), discount: t.off, total: t.total, currency: 'EUR', payment: 'cod', customer: Object.fromEntries(f) };
  $('#form-e').textContent = '';
  if (SHOP.orderEndpoint) { btn.disabled = true; btn.textContent = 'Изпращаме...'; try { const r = await fetch(SHOP.orderEndpoint, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(order) }); if (!r.ok) throw new Error(r.status); } catch { $('#form-e').textContent = 'Поръчката не се изпрати. Провери връзката и опитай пак.'; btn.disabled = false; render(); return; } btn.disabled = false; }
  $('#done-title').textContent = SHOP.orderEndpoint ? 'Поръчката е приета' : 'Касата е в тестов режим'; $('#done-text').textContent = SHOP.orderEndpoint ? `Номер ${id}. Ще се свържем с теб на ${order.customer.phone}.` : 'Поръчката не е изпратена никъде. Така ще изглежда бележката, когато касата се свърже.';
  $('#receipt').replaceChildren(...order.items.map(l => row(`${l.name}, ${l.size}`, l.price + ' €')), ...(t.off ? [row('Отстъпка за комплект', '−' + t.off + ' €')] : []), row('Общо', t.total + ' €', true));
  $('#order').hidden = true; $('#done').hidden = false; $('#checkout').scrollTop = 0; $('#done-title').focus({ preventScroll: true }); if (SHOP.orderEndpoint) { lines = []; e.target.reset(); changed(); }
}
function row(a, b, strong) { const d = document.createElement('div'), x = document.createElement('span'), y = document.createElement('b'); x.textContent = a; y.textContent = b; if (strong) d.className = 'sum'; d.append(x, y); return d; }

export function init(h) {
  hooks = h; $('#p-sizes').innerHTML = '<legend>Размер</legend>' + SHOP.sizes.map(s => `<label><input type="radio" name="size" value="${s}"${s === size ? ' checked' : ''}><span>${s}</span></label>`).join(''); $('#p-sizes').onchange = e => setSize(e.target.value);
  $('#l-sizes').innerHTML = '<legend>Размер</legend>' + SHOP.sizes.map(s => `<label><input type="radio" name="lsize" value="${s}"${s === size ? ' checked' : ''}><span>${s}</span></label>`).join(''); $('#l-sizes').onchange = e => setSize(e.target.value);
  $('#f-sizes').innerHTML = '<legend>Размер</legend>' + SHOP.sizes.map(s => `<label><input type="radio" name="fsize" value="${s}"${s === size ? ' checked' : ''}><span>${s}</span></label>`).join(''); $('#f-sizes').onchange = e => setSize(e.target.value);
  $('#form').addEventListener('submit', submit); for (const id in rules) { const el = document.getElementById(id); el.addEventListener('input', () => { if (el.getAttribute('aria-invalid') === 'true') check(id); }); el.addEventListener('change', () => { if (el.value) check(id); }); }
  $('#again').onclick = () => { $('#done').hidden = true; $('#order').hidden = false; render(); }; $('#test-note').hidden = !!SHOP.orderEndpoint; render(); hooks.onChange(totals());
}
