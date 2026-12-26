// The GET forms also work without scripts. No price calculation is performed here.
(() => {
  const byId = id => document.getElementById(id);
  const ar = document.documentElement.lang === 'ar';
  const text = (fr, arabic) => ar ? arabic : fr;
  const status = byId('status');
  let pending, timer;

  function say(message, persist = false) {
    clearTimeout(timer);
    status.textContent = message;
    if (!persist) timer = setTimeout(() => { status.textContent = ''; }, 1800);
  }

  function cancel() {
    pending?.abort();
    pending = null;
    byId('results').setAttribute('aria-busy', 'false');
    say('');
  }

  function restore() {
    if (!byId('search')) return;
    let last;
    try { last = JSON.parse(sessionStorage.getItem('sila-focus')); } catch { return; }
    if (!last || !/^\d+$/.test(last.id)) return;
    try { sessionStorage.removeItem('sila-focus'); } catch { /* Optional only. */ }
    const card = document.querySelector('[data-lot="' + last.id + '"]');
    if (card) {
      window.scrollTo(0, last.y);
      card.focus({preventScroll:true});
      const box = card.getBoundingClientRect();
      if (box.top < 0 || box.top > innerHeight - 80) card.scrollIntoView({block:'center'});
    } else {
      byId('heading').focus();
      say(text('Lot indisponible', 'الدفعة غير متاحة'));
    }
  }

  async function submit(form) {
    cancel();
    const controller = new AbortController();
    pending = controller;
    const url = new URL(form.action);
    const params = new URLSearchParams(new FormData(form));
    for (const [k,v] of [...params]) if (!v && k !== 'quantity') params.delete(k);
    url.search = params.toString();
    byId('offline').hidden = true;
    byId('results').setAttribute('aria-busy','true');
    say(text('Chargement…', 'جارٍ التحميل…'), true);
    try {
      const response = await fetch(url, { signal:controller.signal, cache:'no-store',
        headers:{'HX-Request':'true','Accept-Language':ar?'ar':'fr'} });
      if (!response.ok && ![404,422].includes(response.status)) throw Error('unavailable');
      const doc = new DOMParser().parseFromString(await response.text(),'text/html');
      const next = doc.getElementById('results');
      if (!next || !doc.getElementById('language')) throw Error('invalid content');
      if (controller !== pending) return;
      byId('results').replaceWith(next);
      byId('language').href = doc.getElementById('language').href;
      document.title = doc.title;
      history.replaceState(null,'',url);
      if (form.id === 'search') {
        say(byId('heading').textContent.trim());
      } else {
        const quantity = byId('quantity');
        if (quantity?.getAttribute('aria-invalid') === 'true') {
          quantity.focus();
          say('');
        } else {
          (byId('calculate') || byId('heading'))?.focus({preventScroll:true});
          say((byId('subtotal') || byId('heading'))?.textContent || '');
        }
      }
      pending = null;
    } catch (error) {
      if (controller !== pending) return;
      cancel();
      byId('offline').hidden = false;
      byId('retry').href = url.href;
    }
  }

  document.addEventListener('submit', event => {
    if (!['search','estimate'].includes(event.target.id)) return;
    event.preventDefault();
    submit(event.target);
  });
  document.addEventListener('click', event => {
    const card = event.target.closest('[data-lot]');
    if (card && !event.ctrlKey && !event.metaKey && !event.shiftKey) {
      try { sessionStorage.setItem('sila-focus', JSON.stringify({id:card.dataset.lot, y:scrollY})); } catch { /* Native focus fallback. */ }
    }
    const form = byId('search') || byId('estimate');
    if (form && event.target.closest('#retry')) {
      event.preventDefault();
      submit(form);
    }
  });
  document.addEventListener('input', event => {
    if (!event.target.form) return;
    cancel();
    if (event.target.id !== 'quantity') return;
    if (byId('quote')) byId('quote').hidden = true;
    byId('quantity-error').hidden = true;
    byId('quantity').setAttribute('aria-invalid','false');
    byId('stale').hidden = false;
  });
  // An edit can precede this deferred script on a slow connection.
  const quantity = byId('quantity');
  if (quantity && quantity.value !== quantity.defaultValue) {
    quantity.dispatchEvent(new Event('input', {bubbles: true}));
  }
  window.addEventListener('pageshow', event => {
    if (event.persisted) location.reload();
    else restore();
  });
})();
