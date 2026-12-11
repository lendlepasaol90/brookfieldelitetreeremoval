/* Site behaviour: navigation, estimate panel, form validation + submission, motion. */
(function () {
  'use strict';

  /* ------------------------------------------------------------------
     FORM ENDPOINT — set this to the URL that should receive estimate
     requests (Formspree, Basin, a Cloudflare Pages Function, etc.).
     The form POSTs multipart/form-data and expects a 2xx response.
     While this is empty, submissions are NOT delivered and visitors
     are told to contact the company directly.
  ------------------------------------------------------------------ */
  var FORM_ENDPOINT = '';

  var doc = document, body = doc.body;
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var $ = function (s, c) { return (c || doc).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || doc).querySelectorAll(s)); };

  /* Header: sticky state, mobile menu, services dropdown */
  var header = $('[data-header]'), burger = $('.burger'), nav = $('#nav');
  var onScroll = function () { header.classList.toggle('is-stuck', window.scrollY > 24); };
  onScroll(); window.addEventListener('scroll', onScroll, { passive: true });
  burger.addEventListener('click', function () {
    var open = body.classList.toggle('nav-open');
    burger.setAttribute('aria-expanded', open);
  });
  $$('.has-sub').forEach(function (li) {
    var btn = $('.nav-btn', li);
    var set = function (v) { li.classList.toggle('open', v); btn.setAttribute('aria-expanded', v); };
    btn.addEventListener('click', function (e) {
      e.stopPropagation();
      var hover = window.innerWidth > 1080 && window.matchMedia('(hover: hover)').matches;
      set(hover ? true : !li.classList.contains('open'));
    });
    li.addEventListener('mouseenter', function () { if (window.innerWidth > 1080) set(true); });
    li.addEventListener('mouseleave', function () { if (window.innerWidth > 1080) set(false); });
    doc.addEventListener('click', function (e) { if (!li.contains(e.target)) set(false); });
    li.addEventListener('keydown', function (e) { if (e.key === 'Escape') { set(false); btn.focus(); } });
  });

  /* Estimate panel opened from the header (and every other CTA) */
  var panel = $('#quote-panel'), lastFocus = null;
  function openPanel(trigger) {
    lastFocus = trigger || doc.activeElement;
    panel.hidden = false;
    body.classList.remove('nav-open'); burger.setAttribute('aria-expanded', 'false');
    requestAnimationFrame(function () { panel.classList.add('is-open'); body.classList.add('qp-open'); });
    var first = $('input:not([tabindex="-1"])', panel); if (first) setTimeout(function () { first.focus(); }, 60);
  }
  function closePanel() {
    panel.classList.remove('is-open'); body.classList.remove('qp-open');
    setTimeout(function () { panel.hidden = true; }, reduce ? 0 : 280);
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }
  $$('[data-open-quote]').forEach(function (b) { b.addEventListener('click', function () { openPanel(b); }); });
  $$('[data-close-quote]').forEach(function (b) { b.addEventListener('click', closePanel); });
  doc.addEventListener('keydown', function (e) {
    if (panel.hidden) return;
    if (e.key === 'Escape') closePanel();
    if (e.key === 'Tab') {
      var f = $$('input:not([tabindex="-1"]),select,textarea,button', panel).filter(function (el) { return el.offsetParent !== null; });
      if (!f.length) return;
      if (e.shiftKey && doc.activeElement === f[0]) { e.preventDefault(); f[f.length - 1].focus(); }
      else if (!e.shiftKey && doc.activeElement === f[f.length - 1]) { e.preventDefault(); f[0].focus(); }
    }
  });

  /* Forms */
  var loadedAt = Date.now();
  var rules = {
    name: function (v) { return v.trim().length >= 2 || 'Please enter your full name.'; },
    phone: function (v) { return v.replace(/\D/g, '').length >= 10 || 'Please enter a 10-digit phone number.'; },
    email: function (v) { return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v.trim()) || 'Please enter a valid email address.'; },
    address: function (v) { return v.trim().length >= 4 || 'Please enter the project address.'; },
    city: function (v) { return v.trim().length >= 2 || 'Please enter the city.'; },
    zip: function (v) { return /^\d{5}(-\d{4})?$/.test(v.trim()) || 'Please enter a 5-digit ZIP code.'; },
    service: function (v) { return !!v || 'Please choose a service.'; },
    property_type: function (v) { return !!v || 'Please choose residential or commercial.'; },
    details: function (v) { return v.trim().length >= 10 || 'Please describe the project in a sentence or two.'; },
    photo: function (v, el) {
      var f = el.files && el.files[0]; if (!f) return true;
      if (!/^image\//.test(f.type)) return 'Please attach an image file.';
      return f.size <= 10 * 1048576 || 'Please attach a photo smaller than 10 MB.';
    }
  };
  function check(el) {
    var rule = rules[el.name]; if (!rule) return true;
    var res = rule(el.value, el), err = doc.getElementById(el.id + '-err');
    var ok = res === true;
    el.setAttribute('aria-invalid', ok ? 'false' : 'true');
    if (err) { err.textContent = ok ? '' : res; el.setAttribute('aria-describedby', err.id); }
    el.closest('.field').classList.toggle('has-error', !ok);
    return ok;
  }
  $$('[data-lead-form]').forEach(function (form) {
    var status = $('.form-status', form), btn = $('button[type=submit]', form), done = $('.form-success', form);
    var fields = $$('input,select,textarea', form).filter(function (el) { return rules[el.name]; });
    fields.forEach(function (el) {
      el.addEventListener('blur', function () { if (el.value || el.getAttribute('aria-invalid') === 'true') check(el); });
      el.addEventListener('input', function () { if (el.getAttribute('aria-invalid') === 'true') check(el); });
    });
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      status.className = 'form-status'; status.textContent = '';
      var bad = fields.filter(function (el) { return !check(el); });
      if (bad.length) { status.classList.add('is-error'); status.textContent = 'Please correct the highlighted fields.'; bad[0].focus(); return; }
      /* Spam protection: honeypot field + minimum time on page */
      if (form.company_website.value || Date.now() - loadedAt < 2500) { form.reset(); status.textContent = 'Thank you.'; return; }
      if (!FORM_ENDPOINT) {
        status.classList.add('is-error');
        status.textContent = 'Online requests are not connected yet. Please reach us using the contact details on this site.';
        return;
      }
      var data = new FormData(form); data.delete('company_website');
      data.append('page', location.href);
      form.classList.add('is-loading'); btn.disabled = true;
      fetch(FORM_ENDPOINT, { method: 'POST', body: data, headers: { Accept: 'application/json' } })
        .then(function (r) { if (!r.ok) throw new Error(r.status); })
        .then(function () {
          form.classList.add('is-done'); done.hidden = false; done.focus(); form.reset();
        })
        .catch(function () {
          status.classList.add('is-error');
          status.textContent = 'Something went wrong sending your request. Please try again, or contact us directly.';
        })
        .then(function () { form.classList.remove('is-loading'); btn.disabled = false; });
    });
  });

  /* Motion: reveal on scroll, image reveal, counters, parallax */
  var revealEls = $$('.reveal, .reveal-img');
  if (reduce || !('IntersectionObserver' in window)) {
    revealEls.forEach(function (el) { el.classList.add('in'); });
  } else {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); } });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    revealEls.forEach(function (el, i) { el.style.transitionDelay = (i % 3) * 70 + 'ms'; io.observe(el); });
    var co = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return; co.unobserve(en.target);
        var el = en.target, to = +el.getAttribute('data-count'), t0 = null;
        (function tick(t) { if (!t0) t0 = t; var p = Math.min((t - t0) / 900, 1); el.textContent = Math.round(to * (1 - Math.pow(1 - p, 3))); if (p < 1) requestAnimationFrame(tick); })(performance.now());
      });
    }, { threshold: 0.6 });
    $$('[data-count]').forEach(function (el) { co.observe(el); });
    var par = $$('[data-parallax] img'), ticking = false;
    if (par.length && window.innerWidth > 900) {
      window.addEventListener('scroll', function () {
        if (ticking) return; ticking = true;
        requestAnimationFrame(function () {
          par.forEach(function (im) {
            var r = im.parentNode.getBoundingClientRect();
            if (r.bottom > 0 && r.top < window.innerHeight) im.style.transform = 'translate3d(0,' + (r.top * -0.06).toFixed(1) + 'px,0) scale(1.08)';
          });
          ticking = false;
        });
      }, { passive: true });
    }
  }

  /* Gallery lightbox */
  var lb = $('.lightbox');
  if (lb) {
    var lbImg = $('img', lb), lbFrom = null;
    var closeLb = function () { lb.hidden = true; if (lbFrom) lbFrom.focus(); };
    $$('[data-lightbox]').forEach(function (a) {
      a.addEventListener('click', function (e) {
        e.preventDefault(); lbFrom = a; lbImg.src = a.getAttribute('href'); lbImg.alt = $('img', a).alt; lb.hidden = false; $('button', lb).focus();
      });
    });
    lb.addEventListener('click', closeLb);
    doc.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !lb.hidden) closeLb(); });
  }

  /* Smooth in-page anchors */
  $$('a[href^="#"]').forEach(function (a) {
    a.addEventListener('click', function (e) {
      var t = doc.getElementById(a.getAttribute('href').slice(1)); if (!t) return;
      e.preventDefault(); t.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth' });
    });
  });
})();
