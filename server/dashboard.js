(function () {
  'use strict';
  var byId = function (id) { return document.getElementById(id); };
  var toggle = byId('toggle');
  var errorBox = byId('error');
  var exportLink = byId('export');
  var exportHref = exportLink.getAttribute('href');
  var main = document.querySelector('main');
  var currentEnabled = null;
  var hasRendered = false;
  var staleShown = false;

  function cell(row, text) {
    var td = document.createElement('td');
    td.textContent = text;
    row.appendChild(td);
  }

  function setBusy(busy, label) {
    toggle.disabled = busy;
    exportLink.setAttribute('aria-disabled', busy ? 'true' : 'false');
    if (busy) {
      exportLink.removeAttribute('href');
    } else {
      exportLink.setAttribute('href', exportHref);
    }
    toggle.textContent = busy ? 'Working…' : label;
    main.setAttribute('aria-busy', busy ? 'true' : 'false');
  }

  function setFailed(message) {
    toggle.disabled = true;
    toggle.textContent = 'Unavailable — retry';
    exportLink.setAttribute('aria-disabled', 'true');
    exportLink.removeAttribute('href');
    main.setAttribute('aria-busy', 'false');
    if (hasRendered) {
      main.setAttribute('data-stale', 'true');
      byId('stale').hidden = false;
    }
    var generated = byId('generated');
    if (!staleShown && generated.textContent !== '—') {
      generated.textContent += ' · stale';
      staleShown = true;
    }
    showError(message);
  }

  function showError(message) {
    byId('error-text').textContent = message;
    errorBox.hidden = false;
  }

  async function getJSON(url, options) {
    var response = await fetch(url, Object.assign({ credentials: 'same-origin' }, options || {}));
    if (!response.ok) {
      var code = response.status;
      throw new Error(code === 401 || code === 403
        ? 'Owner authentication failed. Reload after signing in with the deployment credentials.'
        : 'Request failed (HTTP ' + code + '). Stored counters are unchanged.');
    }
    return response.json();
  }

  function render(stats, health) {
    var paused = !stats.enabled;
    currentEnabled = stats.enabled;
    hasRendered = true;
    staleShown = false;
    main.removeAttribute('data-stale');
    byId('stale').hidden = true;
    byId('collection-state').textContent = paused ? 'Paused — nothing is being recorded' : 'Enabled — recording daily totals';
    byId('backend-state').textContent = health.status === 'ok' ? 'Ready' : 'Not ready';
    byId('retention').textContent = stats.retention_days + ' days UTC';
    byId('generated').textContent = stats.generated_utc.replace('T', ' T');
    byId('total-cli').textContent = String(stats.totals.cli_completed);
    byId('total-routes').textContent = String(stats.totals.route_requests);
    setBusy(false, paused ? 'Resume collection' : 'Pause collection');

    var trend = byId('trend-body');
    trend.textContent = '';
    stats.days.forEach(function (day) {
      var row = document.createElement('tr');
      cell(row, day.day);
      cell(row, String(day.cli_completed));
      cell(row, String(Object.keys(day.routes).reduce(function (sum, key) {
        return sum + day.routes[key];
      }, 0)));
      trend.appendChild(row);
    });
    byId('empty').hidden = stats.totals.cli_completed + stats.totals.route_requests > 0;

    var routes = byId('routes-body');
    routes.textContent = '';
    var keys = Object.keys(stats.totals.routes).sort();
    if (!keys.length) {
      var row = document.createElement('tr');
      var td = document.createElement('td');
      td.colSpan = 2;
      td.textContent = 'No route requests recorded yet.';
      row.appendChild(td);
      routes.appendChild(row);
    }
    keys.forEach(function (key) {
      var row = document.createElement('tr');
      cell(row, key);
      cell(row, String(stats.totals.routes[key]));
      routes.appendChild(row);
    });
  }

  async function load() {
    errorBox.hidden = true;
    setBusy(true, 'Working…');
    try {
      var results = await Promise.all([
        getJSON('/api/admin/stats'),
        getJSON('/api/health')
      ]);
      render(results[0], results[1]);
    } catch (err) {
      setFailed(err.message || 'Could not load operations data.');
    }
  }

  toggle.addEventListener('click', async function () {
    if (currentEnabled === null || toggle.disabled) {
      return;
    }
    var paused = !currentEnabled;
    setBusy(true, 'Working…');
    try {
      await getJSON('/api/admin/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-FG-Admin': '1' },
        body: JSON.stringify({ enabled: paused })
      });
      await load();
    } catch (err) {
      setFailed(err.message || 'Could not change collection state.');
    }
  });
  byId('retry').addEventListener('click', load);
  load();
}());
