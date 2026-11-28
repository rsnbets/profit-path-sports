/* Shared signup client. One file, every page that asks for an email.

   Two jobs:
   1. Tool gate. A page marks its data area with [data-gated] and carries
        <div data-pps-gate data-tags="tool-user" data-source="nfl-player"></div>
      Until the reader gives an email the data area is hidden and the card
      shows. One email unlocks every tool page (shared storage key). A signup
      on any other form on the site unlocks the tools too.
   2. Plain form. A coming-soon page carries
        <div data-pps-form data-tags="lane-march" data-source="pro"></div>
      Nothing to unlock; success says "You're on the list."

   3. Calculator ask. A calculator page carries
        <div data-pps-ask data-tags="calc-user" data-source="odds-converter"></div>
      under its result. The calculator itself is never gated. The same page
      also gets one small slide-in per browser session, shown only after the
      reader has used the calculator, and never on load.

   All of them post JSON to PPS_GATE.endpoint, which talks to GoHighLevel server-side.
   Load this in <head>, not deferred: it hides the gated area before first paint.

   Safety valves: with the endpoint empty the gate is off and the form falls
   back to a mailto. If the endpoint answers "not_configured" the gate opens,
   so a missing server key can never leave the tools stuck shut. */
(function () {
  var PPS_GATE = {
    endpoint: '/api/signup',
    key: 'pps_tools_unlocked',
    signedKey: 'pps_signed_up',          // set after any successful signup: stop asking
    askSeenKey: 'pps_ask_seen',          // sessionStorage: the slide-in showed once this session
    fallbackMail: 'dr.rob@profitpathsports.com'
  };
  var root = document.documentElement;

  function unlocked() { try { return localStorage.getItem(PPS_GATE.key) === '1'; } catch (e) { return false; } }
  function remember() { try { localStorage.setItem(PPS_GATE.key, '1'); } catch (e) {} }
  function signedUp() { try { return localStorage.getItem(PPS_GATE.signedKey) === '1' || unlocked(); } catch (e) { return false; } }
  function markSigned() { try { localStorage.setItem(PPS_GATE.signedKey, '1'); } catch (e) {} }
  function askSeen() { try { return sessionStorage.getItem(PPS_GATE.askSeenKey) === '1'; } catch (e) { return true; } }
  function markAskSeen() { try { sessionStorage.setItem(PPS_GATE.askSeenKey, '1'); } catch (e) {} }
  function validEmail(v) { return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v); }

  // Hide the gated area straight away. The <html> class does the hiding, so
  // page scripts that set inline display on those elements cannot undo it.
  var gateOn = !!PPS_GATE.endpoint && !unlocked();
  if (gateOn) root.classList.add('pps-gated');

  var css = ''
    + 'html.pps-gated [data-gated]{display:none !important}'
    + 'html:not(.pps-gated) [data-pps-gate]{display:none !important}'
    + '.pps-gate-card{max-width:560px;margin:22px auto;padding:24px 22px;text-align:center;background:#0D0D0D;'
    + 'border:1px solid rgba(0,212,255,0.28);border-radius:14px;font-family:"Plus Jakarta Sans",system-ui,sans-serif;color:#F0EEE8}'
    + '.pps-gate-title{font-size:19px;font-weight:800;letter-spacing:-.01em;margin:0 0 8px}'
    + '.pps-gate-note{font-size:14px;line-height:1.55;color:rgba(255,255,255,0.64);margin:0 auto 16px;max-width:44ch}'
    + '.pps-gate-form{display:flex;gap:8px;flex-wrap:wrap;justify-content:center;margin:14px auto 0;max-width:460px}'
    + '.pps-gate-form input[type=email]{flex:1 1 220px;min-width:0;padding:13px 14px;border-radius:10px;font:500 15px "Plus Jakarta Sans",system-ui,sans-serif;'
    + 'color:#F0EEE8;background:#141414;border:1px solid rgba(255,255,255,0.14);outline:none}'
    + '.pps-gate-form input[type=email]:focus{border-color:#00D4FF}'
    + '.pps-gate-form button{padding:13px 20px;border-radius:10px;border:0;cursor:pointer;font:700 15px "Plus Jakarta Sans",system-ui,sans-serif;background:#00D4FF;color:#090909}'
    + '.pps-gate-form button:disabled{opacity:.55;cursor:default}'
    + '.pps-gate-hp{position:absolute !important;left:-9999px !important;width:1px;height:1px;overflow:hidden}'
    + '.pps-gate-msg{min-height:18px;margin:10px 0 0;font:500 13px "Plus Jakarta Sans",system-ui,sans-serif;color:rgba(255,255,255,0.7)}'
    + '.pps-gate-msg.good{color:#4DFF78}'
    + '.pps-ask-card{max-width:620px;width:100%;margin:22px auto;padding:20px 20px 16px;text-align:center;background:#0D0D0D;box-sizing:border-box;'
    + 'border:1px dashed rgba(0,212,255,0.3);border-radius:14px;font-family:"Plus Jakarta Sans",system-ui,sans-serif;color:#F0EEE8}'
    + '.pps-slide{position:fixed;right:16px;bottom:16px;z-index:70;width:340px;max-width:calc(100vw - 32px);box-sizing:border-box;padding:16px 16px 12px;'
    + 'background:#0D0D0D;border:1px solid rgba(0,212,255,0.35);border-radius:14px;box-shadow:0 18px 50px rgba(0,0,0,.65);'
    + 'font-family:"Plus Jakarta Sans",system-ui,sans-serif;color:#F0EEE8;transform:translateY(140%);transition:transform .35s ease}'
    + '.pps-slide.in{transform:translateY(0)}'
    + '.pps-slide .pps-gate-title{font-size:15.5px;margin-right:26px;text-align:left}'
    + '.pps-slide .pps-gate-note{font-size:13px;text-align:left;margin:0 0 4px}'
    + '.pps-slide .pps-gate-form{margin-top:10px}'
    + '.pps-slide-x{position:absolute;top:8px;right:8px;width:30px;height:30px;border:0;border-radius:8px;background:transparent;color:rgba(255,255,255,.6);font-size:20px;line-height:1;cursor:pointer}'
    + '.pps-slide-x:hover{color:#fff;background:rgba(255,255,255,.06)}'
    + '@media (max-width:520px){.pps-slide{right:8px;left:8px;bottom:8px;width:auto;max-width:none;padding:12px 12px 8px}'
    + '.pps-slide .pps-gate-note{display:none}.pps-slide .pps-gate-title{font-size:14.5px;margin-bottom:0}'
    + '.pps-slide .pps-gate-form{flex-wrap:nowrap;margin-top:8px}.pps-slide .pps-gate-form input[type=email]{flex:1 1 120px;padding:11px 12px}'
    + '.pps-slide .pps-gate-form button{padding:11px 14px}.pps-slide .pps-gate-msg{min-height:0;margin-top:6px}}'
    + '@media (prefers-reduced-motion: reduce){.pps-slide{transition:none}}';
  var style = document.createElement('style');
  style.textContent = css;
  (document.head || root).appendChild(style);

  function send(email, tags, source, honeypot) {
    if (!PPS_GATE.endpoint) {
      window.location.href = 'mailto:' + PPS_GATE.fallbackMail
        + '?subject=' + encodeURIComponent('Sign me up')
        + '&body=' + encodeURIComponent('Add me to the list: ' + email + ' (from ' + source + ')');
      return Promise.resolve({ ok: true, mailto: true });
    }
    return fetch(PPS_GATE.endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: email, tags: tags, source: source, website: honeypot })
    }).then(function (r) {
      return r.json().catch(function () { return { ok: false, error: 'bad_reply' }; });
    });
  }

  function formHTML(button) {
    return '<form class="pps-gate-form" novalidate>'
      + '<input type="email" name="email" placeholder="you@email.com" autocomplete="email" aria-label="Email address" required>'
      + '<span class="pps-gate-hp" aria-hidden="true"><label>Website <input type="text" name="website" tabindex="-1" autocomplete="off"></label></span>'
      + '<button type="submit">' + button + '</button>'
      + '</form><p class="pps-gate-msg" role="status"></p>';
  }

  function wire(host, onOK) {
    var form = host.querySelector('form'), msg = host.querySelector('.pps-gate-msg');
    var input = form.querySelector('input[type=email]'), hp = form.querySelector('input[name=website]'), btn = form.querySelector('button');
    var tags = (host.getAttribute('data-tags') || '').split(/[\s,]+/).filter(Boolean);
    var source = host.getAttribute('data-source') || 'site';
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var v = (input.value || '').trim();
      msg.className = 'pps-gate-msg';
      if (!validEmail(v)) { msg.textContent = 'That email does not look right.'; return; }
      btn.disabled = true; msg.textContent = 'Sending...';
      send(v, tags, source, hp.value).then(function (res) {
        if (res && res.ok) { markSigned(); remember(); root.classList.remove('pps-gated'); onOK(msg, form); return; }
        if (res && res.error === 'not_configured') { onOK(msg, form, true); return; }
        btn.disabled = false;
        msg.textContent = res && res.error === 'slow_down' ? 'Too many tries. Wait a minute and try again.' : 'Something went wrong. Try again.';
      }).catch(function () {
        btn.disabled = false; msg.textContent = 'Something went wrong. Try again.';
      });
    });
  }

  function mount() {
    // Tool gate cards
    Array.prototype.forEach.call(document.querySelectorAll('[data-pps-gate]'), function (host) {
      host.classList.add('pps-gate-card');
      host.innerHTML = '<p class="pps-gate-title">Free. One email opens every tool.</p>'
        + '<p class="pps-gate-note">Enter your email to use the Prop Finder, the Streak Scanner and the other tools. One email opens all of them. The calculators need no email.</p>'
        + formHTML('Open the tools');
      wire(host, function () { remember(); root.classList.remove('pps-gated'); });
    });
    // Plain signup forms
    Array.prototype.forEach.call(document.querySelectorAll('[data-pps-form]'), function (host) {
      host.insertAdjacentHTML('beforeend', formHTML('Sign up'));
      wire(host, function (msg, form, unconfigured) {
        form.style.display = 'none';
        msg.className = 'pps-gate-msg good';
        msg.textContent = unconfigured ? 'Signups are not open yet. Check back soon.' : "You're on the list.";
      });
    });
  }

  var ASK_TITLE = 'Want to hear when new tools open?';
  var ASK_NOTE = 'More calculators, the Profit Path lessons and Pro are on the way. Leave an email and we will tell you when each one opens.';

  function thanks(msg, form, unconfigured) {
    form.style.display = 'none';
    msg.className = 'pps-gate-msg good';
    msg.textContent = unconfigured ? 'Signups are not open yet. Check back soon.' : "You're on the list.";
  }

  function mountAsks() {
    var hosts = document.querySelectorAll('[data-pps-ask]');
    if (!hosts.length) return;
    if (signedUp()) { Array.prototype.forEach.call(hosts, function (h) { h.style.display = 'none'; }); return; }
    var first = hosts[0];
    Array.prototype.forEach.call(hosts, function (host) {
      host.classList.add('pps-ask-card');
      host.innerHTML = '<p class="pps-gate-title">' + ASK_TITLE + '</p><p class="pps-gate-note">' + ASK_NOTE + '</p>' + formHTML('Sign up');
      wire(host, function (msg, form, unconfigured) { thanks(msg, form, unconfigured); closeSlide(); });
    });

    // Slide-in: once per session, only after the reader has used the calculator.
    var slide = null, armed = false;
    function closeSlide() { if (slide) { slide.classList.remove('in'); var s = slide; slide = null; setTimeout(function () { s.remove(); }, 400); } }
    function showSlide() {
      if (askSeen() || signedUp() || slide) return;
      markAskSeen();
      slide = document.createElement('div');
      slide.className = 'pps-slide';
      slide.setAttribute('role', 'complementary');
      slide.setAttribute('data-tags', first.getAttribute('data-tags') || '');
      slide.setAttribute('data-source', first.getAttribute('data-source') || 'site');
      slide.innerHTML = '<button type="button" class="pps-slide-x" aria-label="Close">\u00d7</button>'
        + '<p class="pps-gate-title">' + ASK_TITLE + '</p><p class="pps-gate-note">Leave an email. One note when each new tool opens.</p>' + formHTML('Sign up');
      document.body.appendChild(slide);
      slide.querySelector('.pps-slide-x').addEventListener('click', closeSlide);
      wire(slide, function (msg, form, unconfigured) {
        thanks(msg, form, unconfigured);
        Array.prototype.forEach.call(hosts, function (h) { h.style.display = 'none'; });
        setTimeout(closeSlide, 2500);
      });
      requestAnimationFrame(function () { if (slide) slide.classList.add('in'); });
    }
    if (askSeen()) return;
    function onUse(e) {
      var t = e.target;
      if (armed || !t || !t.closest) return;
      if (t.closest('.pps-gate-form') || t.closest('.pps-topbar') || t.closest('.pps-sidebar')) return;
      if (e.type === 'click' && !t.closest('button, .pill, [role=button]')) return;
      armed = true;
      document.removeEventListener('input', onUse, true);
      document.removeEventListener('click', onUse, true);
      setTimeout(showSlide, 6000);           // let them read the result first
    }
    document.addEventListener('input', onUse, true);
    document.addEventListener('click', onUse, true);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mountAsks);
  else mountAsks();

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount);
  else mount();
})();
