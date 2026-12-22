// "Which pillar is slipping for you?" Five taps, and the pavilion becomes the visitor's own.
// pavilion.js reads `check`; the panel also works without the 3D view. Nothing is stored or sent. The WhatsApp button is a button, not a link: Google Analytics can record the address of a tapped link, and this one holds health answers.
export const ASK = [
  { name: 'Sleep', fact: 'Wake up rested' },
  { name: 'Food', fact: 'Energy holds after meals' },
  { name: 'Movement', fact: 'Move for half an hour a day' },
  { name: 'Gut', fact: 'Stomach comfortable after meals' },
  { name: 'Mind', fact: 'Mind switches off after work' },
];
export const SAY = ['Most days', 'Some days', 'Rarely'];
// phase: ask | result | look. at: pillar in view. ans: 0 steady, 1 shaky, 2 slipping, null not asked
export const check = { phase: 'ask', at: 0, ans: ASK.map(() => null), weak: -1, touched: false };

const join = (a, w) => (a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + ` ${w} ` + a[a.length - 1]);
// when more than one pillar is weak, the result still names the signs that need a doctor
const DOCTOR = [[], [], ['chest pain'], ['bleeding', 'weight loss'], ['a low mood most days']];

export function startCheck(el) {
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const panes = [...el.querySelectorAll('[data-pane]')], chips = [...el.querySelectorAll('.chips button')];
  const pane = (n) => panes.find((p) => p.dataset.pane === n);
  const why = el.querySelector('.why'), send = el.querySelector('.send'), also = el.querySelector('.also'), verdict = el.querySelector('.verdict');
  let timer = 0, whatsapp = '';

  const show = (name, focus) => {
    panes.forEach((p) => { p.hidden = p.dataset.pane !== name; });
    chips.forEach((c, i) => {
      const a = check.ans[i], now = check.phase !== 'result' && check.at === i;
      c.dataset.a = a === null ? '' : String(a);
      if (now) c.setAttribute('aria-current', 'true'); else c.removeAttribute('aria-current');
      c.setAttribute('aria-label', ASK[i].name + (a === null ? '' : ', ' + SAY[a].toLowerCase()));
    });
    el.dataset.phase = check.phase;
    el.querySelectorAll('[data-go=result]').forEach((b) => { b.textContent = check.ans.includes(null) ? 'Answer the questions' : 'Back to my result'; });
    // move along with the visitor, but never pull them back if they have gone elsewhere
    const f = document.activeElement; if (!focus || !(f === document.body || el.contains(f))) return;
    pane(name).querySelector('h3').focus({ preventScroll: true });
    if (el.getBoundingClientRect().top < 56 && getComputedStyle(el.parentElement).position !== 'sticky') el.scrollIntoView({ block: 'start', behavior: still ? 'instant' : 'smooth' });
  };
  const ask = (i, focus = true) => {
    check.phase = 'ask'; check.at = i;
    pane('ask' + i).querySelectorAll('.ans button').forEach((b, k) => b.setAttribute('aria-pressed', String(check.ans[i] === k)));
    show('ask' + i, focus);
  };
  const look = (i, focus = true) => { check.phase = 'look'; check.at = i; show('look' + i, focus); };

  const result = () => {
    const worst = Math.max(...check.ans), low = check.ans.flatMap((a, i) => (a === worst ? [i] : [])), w = worst === 0 ? -1 : low[0];
    check.phase = 'result'; check.weak = w; if (w >= 0) check.at = w;
    verdict.textContent = w < 0 ? 'All five look steady.' : `Start with ${['sleep', 'food', 'movement', 'your gut', 'your mind'][w]}.`;
    el.querySelector('[data-go=mine]').hidden = w < 0;
    pane('result').querySelectorAll('[data-for]').forEach((n) => { n.hidden = n.dataset.for !== String(w); });
    const rest = low.slice(1).map((i) => ASK[i].name.toLowerCase()), signs = w < 0 ? [] : low.slice(1).flatMap((i) => DOCTOR[i]); why.hidden = !(w >= 0 && rest.length);
    if (!why.hidden) why.textContent = `${join(rest, 'and').replace(/^./, (c) => c.toUpperCase())} ${rest.length > 1 ? 'are' : 'is'} slipping too. Take one pillar at a time.`;
    also.hidden = !signs.length; also.querySelector('span').textContent = `Also see a doctor for ${join(signs, 'or')}.`; also.querySelector('a').hidden = !low.slice(1).includes(4);
    const lines = ASK.map((q, i) => `${q.name}: ${q.fact.toLowerCase()} - ${SAY[check.ans[i]].toLowerCase()}`);
    whatsapp = 'https://wa.me/918359011231?text=' + encodeURIComponent(`Hi, I did the five pillar check on the Sankalp website.\n\n${lines.join('\n')}\n\nI'd like to book a free call.`);
    show('result', true);
  };

  el.addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.matches('.ans button')) {
      const i = check.at; check.touched = true; check.ans[i] = [...b.parentElement.children].indexOf(b);
      b.parentElement.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
      chips[i].dataset.a = String(check.ans[i]);
      // let the visitor see the pillar move before the next question comes
      clearTimeout(timer); timer = setTimeout(() => { const n = check.ans.indexOf(null); n < 0 ? result() : ask(n); }, still ? 200 : 1250);
      return;
    }
    if (b === send) { window.open(whatsapp, '_blank', 'noopener'); return; }
    clearTimeout(timer); check.touched = true;
    if (b.dataset.go === 'look') look(0);
    else if (b.dataset.go === 'result') check.ans.includes(null) ? ask(check.ans.indexOf(null)) : result();
    else if (b.dataset.go === 'mine') look(check.weak);
    else if (b.dataset.go === 'edit') ask(0);
    else if (b.closest('.chips')) { const i = chips.indexOf(b); check.phase === 'ask' ? ask(i) : look(i); }
  });
  ask(0, false);
}
