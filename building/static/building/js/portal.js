/**
 * Urban Mixed-Use Portal - progressive enhancement.
 * Every page works without this file; it adds the theme switch, the mobile menu,
 * toasts, table filtering, the password helpers, the live area preview and the
 * building-section inspector. Text is only ever inserted with textContent.
 */
(function () {
  'use strict';

  var root = document.documentElement;
  var $ = function (sel, ctx) { return (ctx || document).querySelector(sel); };
  var $$ = function (sel, ctx) { return Array.prototype.slice.call((ctx || document).querySelectorAll(sel)); };

  /* ---- Theme (the initial value is set by an inline script in <head>) ---- */
  function setTheme(theme) {
    root.setAttribute('data-theme', theme);
    try { localStorage.setItem('portal-theme', theme); } catch (e) { /* private mode */ }
    document.dispatchEvent(new CustomEvent('portal:themechange', { detail: { theme: theme } }));
  }
  $$('[data-theme-toggle]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      setTheme(root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
    });
  });

  /* ---- Mobile navigation ---- */
  var navToggle = $('[data-nav-toggle]');
  var nav = $('#main-nav');
  if (navToggle && nav) {
    navToggle.addEventListener('click', function () {
      var open = nav.classList.toggle('open');
      navToggle.setAttribute('aria-expanded', String(open));
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && nav.classList.contains('open')) {
        nav.classList.remove('open');
        navToggle.setAttribute('aria-expanded', 'false');
        navToggle.focus();
      }
    });
  }

  /* ---- User dropdown ---- */
  var menu = $('[data-user-menu]');
  if (menu) {
    var trigger = $('[data-user-trigger]', menu);
    var close = function () { menu.classList.remove('open'); trigger.setAttribute('aria-expanded', 'false'); };
    trigger.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = menu.classList.toggle('open');
      trigger.setAttribute('aria-expanded', String(open));
    });
    document.addEventListener('click', function (e) { if (!menu.contains(e.target)) { close(); } });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') { close(); } });
  }

  /* ---- Messages: server-rendered .flash blocks become dismissible toasts ---- */
  $$('.flash').forEach(function (flash) {
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.setAttribute('aria-label', 'Dismiss message');
    btn.innerHTML = '<svg class="icon icon-sm" aria-hidden="true"><use href="#i-x"></use></svg>';
    var dismiss = function () {
      flash.classList.add('out');
      setTimeout(function () { flash.remove(); }, 220);
    };
    btn.addEventListener('click', dismiss);
    flash.appendChild(btn);
    if (!flash.classList.contains('error')) { setTimeout(dismiss, 6500); }
  });

  /* ---- Table filter: <input data-target="tableId"> ---- */
  $$('input[data-target]').forEach(function (input) {
    var table = document.getElementById(input.getAttribute('data-target'));
    if (!table) { return; }
    var empty = document.querySelector('[data-empty-for="' + table.id + '"]');
    input.addEventListener('input', function () {
      var q = input.value.trim().toLowerCase();
      var visible = 0;
      $$('tbody tr', table).forEach(function (row) {
        var show = row.textContent.toLowerCase().indexOf(q) !== -1;
        row.style.display = show ? '' : 'none';
        if (show) { visible += 1; }
      });
      if (empty) { empty.style.display = visible ? 'none' : 'block'; }
    });
  });

  /* ---- Auto-submit the EV charger status select ---- */
  $$('select[data-autosubmit]').forEach(function (select) {
    select.addEventListener('change', function () { select.form.submit(); });
  });

  /* ---- Password: show / hide and strength meter ---- */
  $$('[data-toggle-password]').forEach(function (btn) {
    var input = document.getElementById(btn.getAttribute('data-toggle-password'));
    if (!input) { return; }
    btn.addEventListener('click', function () {
      var hidden = input.type === 'password';
      input.type = hidden ? 'text' : 'password';
      btn.setAttribute('aria-pressed', String(hidden));
      btn.setAttribute('aria-label', hidden ? 'Hide password' : 'Show password');
    });
  });
  var pw = $('[data-strength-for]');
  if (pw) {
    var field = document.getElementById(pw.getAttribute('data-strength-for'));
    if (field) {
      field.addEventListener('input', function () {
        var v = field.value, score = 0;
        if (v.length >= 8) { score += 1; }
        if (v.length >= 12) { score += 1; }
        if (/[a-z]/.test(v) && /[A-Z]/.test(v)) { score += 1; }
        if (/\d/.test(v) && /[^A-Za-z0-9]/.test(v)) { score += 1; }
        if (!v) { score = 0; }
        pw.setAttribute('data-level', String(score));
        pw.firstElementChild.style.width = (score * 25) + '%';
      });
    }
  }

  /* ---- Space form: live area preview ---- */
  var preview = $('[data-area-preview]');
  if (preview) {
    var w = document.getElementById('id_width_mm');
    var d = document.getElementById('id_depth_mm');
    var room = $('[data-room]', preview);
    var out = $('[data-area-out]', preview);
    var dims = $('[data-dims-out]', preview);
    var update = function () {
      var wv = parseFloat(w.value), dv = parseFloat(d.value);
      if (!(wv > 0 && dv > 0)) {
        out.textContent = '–'; dims.textContent = 'Enter a width and a depth';
        room.style.width = '40%'; room.style.height = '40%';
        return;
      }
      var ratio = wv / dv;
      room.style.width = (ratio >= 1 ? 92 : 92 * ratio) + '%';
      room.style.height = (ratio >= 1 ? 92 / ratio : 92) + '%';
      out.textContent = ((wv * dv) / 1e6).toLocaleString('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 2 }) + ' m²';
      dims.textContent = wv.toLocaleString('en-US') + ' × ' + dv.toLocaleString('en-US') + ' mm';
    };
    [w, d].forEach(function (el) { if (el) { el.addEventListener('input', update); } });
    update();
  }

  /* ---- Building section inspector (dashboard) ---- */
  var inspector = $('[data-inspector]');
  if (inspector) {
    var set = function (name, text) {
      var el = $('[data-f="' + name + '"]', inspector);
      if (el) { el.textContent = text; }
    };
    var show = function (link) {
      $$('.sec-link.is-active').forEach(function (l) { l.classList.remove('is-active'); });
      link.classList.add('is-active');
      var use = link.getAttribute('data-use');
      set('title', link.getAttribute('data-title'));
      set('level', link.getAttribute('data-level'));
      set('height', link.getAttribute('data-height'));
      set('spaces', link.getAttribute('data-spaces'));
      set('area', link.getAttribute('data-area'));
      var badge = $('[data-f="use"]', inspector);
      if (badge) { badge.textContent = link.getAttribute('data-use-label'); badge.className = 'badge use-' + use; }
    };
    var links = $$('.sec-link[data-title]');
    links.forEach(function (link) {
      link.addEventListener('mouseenter', function () { show(link); });
      link.addEventListener('focus', function () { show(link); });
    });
    var start = links.filter(function (l) { return l.getAttribute('data-code') === 'G'; })[0] || links[0];
    if (start) { show(start); }
  }
})();
