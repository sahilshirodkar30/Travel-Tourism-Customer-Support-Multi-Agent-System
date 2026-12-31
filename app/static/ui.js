// Presentation only. Chat and approval logic stays in app.js.
(() => {
  const byId = id => document.getElementById(id);
  const area = byId('chatArea'), list = byId('messages'), form = byId('chat');
  const input = byId('question'), toggle = byId('toggle');
  const send = form.querySelector('button');
  const KEY = 'travel_recents';

  const resize = () => {
    input.style.height = 'auto';
    input.style.height = input.scrollHeight + 'px';
  };
  input.addEventListener('input', resize);
  input.addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      if (!send.disabled) form.requestSubmit();
    }
  });

  const load = () => {
    try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch { return []; }
  };
  const render = items => byId('recents').replaceChildren(...items.map(text => {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'recent';
    b.textContent = b.title = text;
    b.onclick = () => { input.value = text; resize(); input.focus(); };
    return b;
  }));
  render(load());

  // Capture phase: read the question before app.js clears the box
  document.addEventListener('submit', () => {
    const q = input.value.trim();
    setTimeout(resize);
    form.querySelector('.plus').open = false;
    if (!q || send.disabled) return;
    const items = [q, ...load().filter(x => x !== q)].slice(0, 15);
    try { localStorage.setItem(KEY, JSON.stringify(items)); } catch {}
    render(items);
  }, true);

  // Clears the screen. Blocked while a reply or an approval is pending.
  byId('newChat').onclick = () => { if (!send.disabled) location.reload(); };

  document.querySelectorAll('[data-side]').forEach(b =>
    b.onclick = () => document.body.classList.toggle('side-toggled'));

  toggle.onclick = () =>
    toggle.setAttribute('aria-expanded', document.body.classList.toggle('show-activity'));

  new MutationObserver(() => {
    area.classList.toggle('empty', !list.children.length);
    list.querySelectorAll('.message:not(.user)').forEach(m =>
      m.classList.toggle('loading', m.textContent === 'Agents are working…'));
  }).observe(list, { childList: true, subtree: true });
})();