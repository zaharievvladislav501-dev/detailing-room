/* Company details and privacy facts, filled from SITE.legal (see config.js).
   An empty value shows as a visible "за попълване" note, never as invented data. */
import { SITE } from './config.js';

export function fillLegal(root = document) {
  const L = SITE.legal || {};
  const a = SITE.address;
  const values = {
    company: L.company,
    eik: L.eik,
    seat: L.seat,
    vat: L.vat,
    retention: L.retention,
    updated: L.updated,
    email: SITE.email,
    phone: SITE.phonePrimary.display,
    studio: `${a.street}, ${a.district}, ${a.city}`,
  };
  root.querySelectorAll('[data-legal]').forEach((el) => {
    const key = el.dataset.legal;
    if (key === 'vat-row') { el.hidden = L.vat === false; return; }
    const v = values[key];
    if (v) { el.textContent = v; el.classList.remove('is-todo'); }
    else { el.textContent = 'за попълване'; el.classList.add('is-todo'); }
  });
  root.querySelectorAll('[data-legal-mail]').forEach((el) => { el.href = `mailto:${SITE.email}`; });
}
