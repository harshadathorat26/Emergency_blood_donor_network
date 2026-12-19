(() => {
  'use strict';

  document.querySelectorAll('tr.owned').forEach(row => {
    row.addEventListener('click', event => {
      if (!event.target.closest('a, button, form') && !window.getSelection().toString()) {
        row.querySelector('.request-title').click();
      }
    });
  });

  const results = document.getElementById('donor-results');
  const filters = document.getElementById('donor-filters');
  const warning = document.getElementById('refresh-warning');
  const csrf = document.querySelector('input[name=csrfmiddlewaretoken]')?.value;
  let refreshController;
  const sessions = new Set();

  function label() {
    const note = results?.querySelector('.refresh-label');
    if (note) note.textContent = 'Refreshes every 8s · ';
  }

  async function refresh() {
    if (!results || results.dataset.closed === 'yes' || document.hidden) return;
    refreshController?.abort();
    const controller = new AbortController();
    refreshController = controller;
    const timer = setTimeout(() => controller.abort(), 7200);
    try {
      const response = await fetch(location.href, {
        signal: controller.signal, cache: 'no-store', headers: {'X-Donor-List': 'refresh'}
      });
      if (response.redirected || response.status === 404) {
        location.reload();
        return;
      }
      if (!response.ok) throw Error();
      const html = await response.text();
      if (controller !== refreshController) return;
      const content = new DOMParser().parseFromString(html, 'text/html');
      const state = content.querySelector('[data-state]')?.dataset.state;
      if (state === 'closed') {
        location.reload();
        return;
      }
      if (state !== 'open') throw Error();
      const activeId = results.contains(document.activeElement) && document.activeElement.id;
      results.replaceChildren(...content.body.children);
      results.hidden = false;
      warning.hidden = true;
      if (activeId) document.getElementById(activeId)?.focus({preventScroll: true});
      label();
    } catch {
      if (controller !== refreshController) return;
      results.hidden = true;
      warning.textContent = 'Could not refresh distances. Retrying in a few seconds…';
      warning.hidden = false;
    } finally {
      clearTimeout(timer);
    }
  }

  if (results && results.dataset.closed !== 'yes') {
    label();
    setInterval(refresh, 8000);
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) results.hidden = true;
      else refresh();
    });
    filters.addEventListener('submit', event => {
      event.preventDefault();
      const url = new URL(location.href);
      url.search = new URLSearchParams(new FormData(filters));
      history.replaceState(null, '', url);
      refresh();
    });
    filters.querySelector('.reset').addEventListener('click', event => {
      event.preventDefault();
      filters.querySelectorAll('select, input').forEach(field => {
        if (field.type === 'checkbox') field.checked = false;
        else field.value = '';
      });
      history.replaceState(null, '', location.pathname);
      refresh();
    });
  }

  document.querySelectorAll('.sharing').forEach(box => {
    const button = box.querySelector('button');
    const status = box.querySelector('.geo-status');
    const endpoint = box.dataset.endpoint;
    let current;
    button.hidden = false;

    function message(text, problem = false) {
      status.textContent = text;
      status.classList.toggle('problem', problem);
    }

    function send(session, values, leaving = false) {
      return fetch(endpoint, {
        method: 'POST', mode: 'same-origin', cache: 'no-store', keepalive: leaving,
        headers: {'X-CSRFToken': csrf},
        body: new URLSearchParams({token: session.token, ...values})
      });
    }

    function stop(reason = 'Sharing stopped.', leaving = false) {
      if (!current) return;
      const session = current;
      current = null;
      sessions.delete(stop);
      navigator.geolocation.clearWatch(session.watch);
      clearInterval(session.timer);
      clearTimeout(session.trailing);
      button.textContent = button.dataset.start;
      button.setAttribute('aria-pressed', 'false');
      message(reason, reason !== 'Sharing stopped.');
      send(session, {action: 'stop'}, true).then(response => {
        if (!response.ok) throw Error();
        if (!leaving) refresh();
      }).catch(() => {
        if (!current) message('Stopped locally. The last fix expires within 60 seconds.', true);
      });
    }

    function start() {
      if (!window.isSecureContext || !navigator.geolocation) {
        message('Use HTTPS or localhost and enable device location.', true);
        return;
      }
      const session = {
        token: Array.from(crypto.getRandomValues(new Uint8Array(16)),
          byte => byte.toString(16).padStart(2, '0')).join(''),
        last: 0, busy: false
      };
      current = session;
      sessions.add(stop);
      button.textContent = 'Stop sharing';
      button.setAttribute('aria-pressed', 'true');
      message('Waiting for device location…');

      function fail(error) {
        if (session !== current) return;
        if (error.code === 1) stop('Location denied. Allow access in your browser to retry.');
        else message('Waiting for a fresh reading. Check device location settings.', true);
      }
      async function update(position) {
        if (session !== current || document.hidden) return;
        clearTimeout(session.trailing);
        const now = Date.now();
        const age = Math.max(0, (now - position.timestamp) / 1000);
        if (age > 20) {
          message('Waiting for a current reading. Check device location settings.', true);
          return;
        }
        // Keep the most recent movement even when it occurs inside the throttle interval.
        const remaining = 3000 - (now - session.last);
        if (remaining > 0 || session.busy) {
          session.trailing = setTimeout(() => update(position), Math.max(remaining, 400));
          return;
        }
        session.last = now;
        session.busy = true;
        const {latitude, longitude, accuracy} = position.coords;
        try {
          const response = await send(session, {lat: latitude, lon: longitude, accuracy, age});
          if (session !== current) return;
          if (response.redirected || !response.ok) {
            stop(response.status === 409 ? 'Request closed or sharing ended.' : 'Sharing failed. Reload and retry.');
            return;
          }
          message('Sharing · ±' + Math.round(accuracy) + ' m · ' + new Date().toLocaleTimeString());
          refresh();
        } catch {
          if (session === current) stop('Connection lost. Restart sharing when online.');
        } finally {
          session.busy = false;
        }
      }

      const options = {enableHighAccuracy: true, maximumAge: 0, timeout: 11000};
      session.watch = navigator.geolocation.watchPosition(update, fail, options);
      // Some phones stop emitting watch events while stationary.
      session.timer = setInterval(() => {
        if (!document.hidden && Date.now() - session.last >= 10000) {
          navigator.geolocation.getCurrentPosition(update, fail, options);
        }
      }, 12000);
    }

    button.addEventListener('click', () => current ? stop() : start());
    document.addEventListener('visibilitychange', () => {
      if (document.hidden && current) stop('Sharing stopped while away. Tap to resume.');
    });
  });

  window.addEventListener('pagehide', () => {
    for (const stop of sessions) stop('Sharing stopped.', true);
  });
  window.addEventListener('pageshow', event => {
    if (event.persisted) location.reload();
  });
})();
