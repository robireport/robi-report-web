(function () {
  var STORAGE_KEY = 'robi-report-cart';
  var MAX_QTY = 10;
  var memory = [];
  var persistOk = true;
  var pageBound = false;

  function siteRoot() {
    var el = document.currentScript;
    var src = el && el.getAttribute('src');
    if (!src) {
      var scripts = document.querySelectorAll('script[src*="cart.js"]');
      src = scripts.length ? scripts[scripts.length - 1].getAttribute('src') : '';
    }
    return String(src || '').replace(/assets\/cart\.js(\?[^#]*)?(#.*)?$/, '');
  }

  var root = siteRoot();

  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, function (ch) {
      return {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;'
      }[ch];
    });
  }

  function money(amount) {
    return '$' + (Math.round(amount * 100) / 100).toFixed(2);
  }

  function clampQty(qty) {
    var next = parseInt(qty, 10);
    if (!next || next < 1) return 1;
    if (next > MAX_QTY) return MAX_QTY;
    return next;
  }

  function normalize(item) {
    if (!item || typeof item.id !== 'string' || !/^[a-z0-9-]+$/.test(item.id)) return null;
    if (typeof item.name !== 'string' || !item.name) return null;
    var price = Number(item.price);
    if (!isFinite(price) || price < 0) return null;
    return {
      id: item.id,
      name: item.name,
      color: typeof item.color === 'string' ? item.color : '',
      colorLabel: typeof item.colorLabel === 'string' ? item.colorLabel : '',
      price: Math.round(price * 100) / 100,
      image: typeof item.image === 'string' ? item.image : '',
      href: typeof item.href === 'string' && item.href ? item.href : 'shop.html',
      qty: clampQty(item.qty || 1)
    };
  }

  function read() {
    if (!persistOk) return memory.map(function (item) { return Object.assign({}, item); });
    try {
      var raw = localStorage.getItem(STORAGE_KEY);
      var data = raw ? JSON.parse(raw) : [];
      if (!Array.isArray(data)) return [];
      return data.map(normalize).filter(Boolean);
    } catch (err) {
      persistOk = false;
      return memory.map(function (item) { return Object.assign({}, item); });
    }
  }

  function countItems(items) {
    return items.reduce(function (sum, item) { return sum + item.qty; }, 0);
  }

  function subtotal(items) {
    return items.reduce(function (sum, item) { return sum + item.price * item.qty; }, 0);
  }

  function write(items, focusSelector) {
    memory = items.map(function (item) { return Object.assign({}, item); });
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(memory));
    } catch (err) {
      persistOk = false;
    }
    renderBadge();
    renderPage();
    if (focusSelector) {
      var el = document.querySelector('#cart-root ' + focusSelector);
      if (el) el.focus();
    }
    document.dispatchEvent(new CustomEvent('robi-cart-updated'));
  }

  function add(item) {
    var next = normalize(Object.assign({}, item, { qty: item && item.qty ? item.qty : 1 }));
    if (!next) return read();
    var items = read();
    var existing = null;
    items.forEach(function (row) {
      if (row.id === next.id) existing = row;
    });
    if (existing) {
      existing.qty = clampQty(existing.qty + next.qty);
    } else {
      items.push(next);
    }
    write(items);
    return items;
  }

  function setQty(id, qty, focusAction) {
    var nextQty = clampQty(qty);
    var focus = focusAction ? '[data-action="' + focusAction + '"][data-id="' + id + '"]' : '';
    write(read().map(function (item) {
      if (item.id !== id) return item;
      item.qty = nextQty;
      return item;
    }), focus);
  }

  function remove(id) {
    write(read().filter(function (item) { return item.id !== id; }));
  }

  var CHECKOUT_URL = 'https://formsubmit.co/ajax/matthew.robi@robireport.com';
  var placedOrder = null;

  function orderLines(items) {
    return items.map(function (item) {
      var color = item.colorLabel ? ' (' + item.colorLabel + ')' : '';
      return '- ' + item.name + color + ' x ' + item.qty + ' — ' + money(item.price * item.qty);
    }).join('\n');
  }

  function isShopPage() {
    return /(?:^|\/)(?:shop|cart|product-[^/]+)\.html$/.test(location.pathname);
  }

  function renderBadge() {
    var link = document.querySelector('.nav-cart');
    if (!link) return;
    var total = countItems(read());
    var badge = link.querySelector('.nav-cart-count');
    if (badge) {
      badge.textContent = total > 99 ? '99+' : String(total);
      badge.hidden = total === 0;
    }
    link.setAttribute('aria-label', total === 1 ? 'Cart, 1 item' : 'Cart, ' + total + ' items');
  }

  function mountButton() {
    var actions = document.querySelector('.nav .nav-actions');
    var existing = document.querySelector('.nav-cart');
    if (!isShopPage()) {
      if (existing) existing.remove();
      return;
    }
    if (!actions || existing) {
      renderBadge();
      return;
    }
    var link = document.createElement('a');
    link.className = 'nav-cart';
    link.href = root + 'cart.html';
    if (/(^|\/)cart\.html$/.test(location.pathname)) {
      link.classList.add('is-active');
      link.setAttribute('aria-current', 'page');
    }
    link.innerHTML =
      '<span class="nav-cart-icon" aria-hidden="true">' +
        '<img src="' + root + 'assets/shop/nav-hoop.png" alt="" width="44" height="38" />' +
      '</span>' +
      '<span class="nav-cart-count" hidden>0</span>';
    actions.insertBefore(link, actions.firstChild);
    renderBadge();
  }

  function swish(fromEl) {
    var hoop = document.querySelector('.nav-cart-icon');
    if (!hoop) return;
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    var ball = document.createElement('img');
    ball.className = 'nav-cart-ball';
    ball.src = root + 'assets/shop/nav-basketball.png';
    ball.alt = '';
    document.body.appendChild(ball);
    var start = fromEl && fromEl.getBoundingClientRect ? fromEl.getBoundingClientRect() : null;
    var sx = start ? start.left + start.width / 2 : window.innerWidth * 0.7;
    var sy = start ? start.top + 8 : window.innerHeight * 0.62;
    var hoopRect = hoop.getBoundingClientRect();
    var ex = hoopRect.left + hoopRect.width / 2;
    var ey = hoopRect.top + hoopRect.height * 0.22;
    var throughY = hoopRect.bottom + 14;
    var peakY = Math.max(18, Math.min(sy, ey) - 160);
    var midX = sx + (ex - sx) * 0.55;
    function frame(x, y, scale, opacity) {
      return {
        transform: 'translate(' + (x - 18) + 'px,' + (y - 18) + 'px) scale(' + scale + ')',
        opacity: opacity
      };
    }
    var anim = ball.animate([
      Object.assign(frame(sx, sy, 1, 1), { offset: 0 }),
      Object.assign(frame(midX, peakY, 0.9, 1), { offset: 0.62 }),
      Object.assign(frame(ex, ey, 0.46, 1), { offset: 0.84 }),
      Object.assign(frame(ex, throughY, 0.2, 0), { offset: 1 })
    ], { duration: 1100, easing: 'linear', fill: 'forwards' });
    window.setTimeout(function () {
      hoop.classList.remove('is-swish');
      void hoop.offsetWidth;
      hoop.classList.add('is-swish');
    }, 900);
    function done() { if (ball.parentNode) ball.remove(); }
    anim.onfinish = done;
    window.setTimeout(done, 1000);
  }

  function renderConfirmation(order) {
    var rootEl = document.getElementById('cart-root');
    var countEl = document.getElementById('cart-count-label');
    if (countEl) countEl.textContent = 'Order sent';
    if (!rootEl) return;
    var lines = order.items.map(function (item) {
      var color = item.colorLabel ? ' · ' + escapeHtml(item.colorLabel) : '';
      return '<li>' + escapeHtml(item.name) + color + ' × ' + item.qty + '</li>';
    }).join('');
    rootEl.innerHTML =
      '<div class="cart-sent">' +
        '<h2>Order sent</h2>' +
        '<p>The shop has your order. A reply will go to <strong>' + escapeHtml(order.email) + '</strong> to confirm payment and shipping.</p>' +
        '<ul class="cart-sent-items">' + lines + '</ul>' +
        '<a class="btn btn-primary btn-lg" href="' + escapeHtml(root + 'shop.html') + '">Continue shopping</a>' +
      '</div>';
  }

  function renderPage() {
    var rootEl = document.getElementById('cart-root');
    if (!rootEl) return;
    if (placedOrder) {
      renderConfirmation(placedOrder);
      return;
    }
    var items = read();
    var countEl = document.getElementById('cart-count-label');
    if (countEl) {
      var total = countItems(items);
      countEl.textContent = total === 1 ? '1 item' : total + ' items';
    }
    if (!items.length) {
      rootEl.innerHTML =
        '<div class="cart-empty">' +
          '<h2>Your cart is empty</h2>' +
          '<p>The Seattle Loves Ball hat is in the shop when you are ready.</p>' +
          '<a class="btn btn-primary btn-lg" href="' + escapeHtml(root + 'shop.html') + '">Continue shopping</a>' +
        '</div>';
      return;
    }

    var rows = items.map(function (item) {
      var color = item.colorLabel ? escapeHtml(item.colorLabel) + ' · ' : '';
      var image = item.image
        ? '<img src="' + escapeHtml(root + item.image) + '" alt="" width="96" height="96" />'
        : '';
      var href = escapeHtml(root + item.href);
      var decDisabled = item.qty <= 1 ? ' disabled' : '';
      var incDisabled = item.qty >= MAX_QTY ? ' disabled' : '';
      return (
        '<li class="cart-item">' +
          '<a class="cart-item-media" href="' + href + '">' + image + '</a>' +
          '<div class="cart-item-info">' +
            '<a class="cart-item-name" href="' + href + '">' + escapeHtml(item.name) + '</a>' +
            '<p class="cart-item-meta">' + color + money(item.price) + ' each</p>' +
            '<button type="button" class="cart-remove" data-action="remove" data-id="' + item.id + '">Remove</button>' +
          '</div>' +
          '<div class="cart-qty" role="group" aria-label="Quantity for ' + escapeHtml(item.name) + '">' +
            '<button type="button" data-action="dec" data-id="' + item.id + '" aria-label="Decrease quantity"' + decDisabled + '>&minus;</button>' +
            '<span class="cart-qty-value">' + item.qty + '</span>' +
            '<button type="button" data-action="inc" data-id="' + item.id + '" aria-label="Increase quantity"' + incDisabled + '>+</button>' +
          '</div>' +
          '<p class="cart-item-line">' + money(item.price * item.qty) + '</p>' +
        '</li>'
      );
    }).join('');

    rootEl.innerHTML =
      '<div class="cart-layout">' +
        '<ul class="cart-list">' + rows + '</ul>' +
        '<aside class="cart-summary">' +
          '<h2>Order summary</h2>' +
          '<p class="cart-summary-row"><span>Subtotal</span><strong>' + money(subtotal(items)) + '</strong></p>' +
          '<p class="cart-summary-note">We email you to confirm payment and shipping. Nothing is charged on this page.</p>' +
          '<form class="cart-checkout" id="cart-checkout-form">' +
            '<label class="cart-field">Name' +
              '<input name="name" type="text" required autocomplete="name" maxlength="120" />' +
            '</label>' +
            '<label class="cart-field">Email' +
              '<input name="email" type="email" required autocomplete="email" maxlength="160" />' +
            '</label>' +
            '<label class="cart-field">Shipping address' +
              '<textarea name="address" required autocomplete="shipping street-address" rows="3" maxlength="500"></textarea>' +
            '</label>' +
            '<p class="cart-checkout-error" id="cart-checkout-error" hidden></p>' +
            '<div class="cart-checkout-fallback" id="cart-checkout-fallback" hidden>' +
              '<a class="btn btn-outline btn-lg" id="cart-checkout-gmail" target="_blank" rel="noopener noreferrer" href="https://mail.google.com/">Open in Gmail</a>' +
              '<a class="btn btn-outline btn-lg" id="cart-checkout-outlook" target="_blank" rel="noopener noreferrer" href="https://outlook.live.com/">Open in Outlook</a>' +
            '</div>' +
            '<button type="submit" class="btn btn-primary btn-lg">Checkout by email</button>' +
          '</form>' +
          '<a class="btn btn-outline btn-lg" href="' + escapeHtml(root + 'shop.html') + '">Continue shopping</a>' +
        '</aside>' +
      '</div>';
  }

  function onPageClick(event) {
    var rootEl = document.getElementById('cart-root');
    if (!rootEl) return;
    var btn = event.target.closest('[data-action]');
    if (!btn || !rootEl.contains(btn)) return;
    var id = btn.getAttribute('data-id');
    var action = btn.getAttribute('data-action');
    var current = null;
    read().forEach(function (item) {
      if (item.id === id) current = item;
    });
    if (!current) return;
    if (action === 'inc') setQty(id, current.qty + 1, 'inc');
    else if (action === 'dec') setQty(id, current.qty - 1, 'dec');
    else if (action === 'remove') remove(id);
  }

  function showCheckoutError(form, message) {
    var errorEl = form.querySelector('#cart-checkout-error');
    if (!errorEl) return;
    errorEl.textContent = message;
    errorEl.hidden = false;
  }

  function showMailFallback(form, items, name, email, address) {
    var fallback = form.querySelector('#cart-checkout-fallback');
    var gmail = form.querySelector('#cart-checkout-gmail');
    var outlook = form.querySelector('#cart-checkout-outlook');
    if (!fallback || !gmail || !outlook) return;
    var body = [
      'Hi Robi Report,',
      '',
      'I would like to order:',
      '',
      orderLines(items),
      '',
      'Subtotal: ' + money(subtotal(items)),
      '',
      'Name: ' + name,
      'Email: ' + email,
      'Shipping address: ' + address
    ].join('\n');
    var subject = 'Order: Robi Report Shop';
    var to = 'matthew.robi@robireport.com';
    gmail.href = 'https://mail.google.com/mail/?view=cm&fs=1&to=' +
      encodeURIComponent(to) + '&su=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(body);
    outlook.href = 'https://outlook.live.com/mail/0/deeplink/compose?to=' +
      encodeURIComponent(to) + '&subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(body);
    fallback.hidden = false;
  }

  function onCheckout(event) {
    var form = event.target;
    if (!form || form.id !== 'cart-checkout-form') return;
    event.preventDefault();
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }
    var items = read();
    if (!items.length) return;
    var name = form.name.value.trim();
    var email = form.email.value.trim();
    var address = form.address.value.trim();
    var button = form.querySelector('button[type="submit"]');
    var errorEl = form.querySelector('#cart-checkout-error');
    if (errorEl) errorEl.hidden = true;
    if (button) {
      button.disabled = true;
      button.textContent = 'Sending…';
    }
    var payload = {
      name: name,
      email: email,
      address: address,
      order: orderLines(items),
      subtotal: money(subtotal(items)),
      _subject: 'Order: Robi Report Shop',
      _template: 'table',
      _replyto: email,
      _captcha: 'false'
    };
    fetch(CHECKOUT_URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json'
      },
      body: JSON.stringify(payload)
    }).then(function (response) {
      return response.text().then(function (text) {
        var data = {};
        try { data = JSON.parse(text); } catch (err) { data = {}; }
        if (!response.ok || data.success === false || data.success === 'false' || !data.success) {
          throw new Error('Unable to send the order.');
        }
        return data;
      });
    }).then(function () {
      placedOrder = {
        email: email,
        items: items.map(function (item) { return Object.assign({}, item); })
      };
      memory = [];
      try {
        localStorage.setItem(STORAGE_KEY, '[]');
      } catch (err) {
        persistOk = false;
      }
      renderBadge();
      renderPage();
    }).catch(function () {
      if (button) {
        button.disabled = false;
        button.textContent = 'Checkout by email';
      }
      showCheckoutError(form, 'The order did not send from here. Open it in your email instead.');
      showMailFallback(form, items, name, email, address);
    });
  }

  function bindPage() {
    var rootEl = document.getElementById('cart-root');
    if (!rootEl || pageBound) return;
    pageBound = true;
    rootEl.addEventListener('click', onPageClick);
    rootEl.addEventListener('submit', onCheckout);
  }

  function boot() {
    mountButton();
    bindPage();
    renderPage();
  }

  window.RobiCart = {
    add: add,
    setQty: setQty,
    remove: remove,
    read: read,
    swish: swish,
    count: function () { return countItems(read()); }
  };

  boot();
  document.addEventListener('DOMContentLoaded', boot);
  window.addEventListener('storage', function (event) {
    if (event.key === STORAGE_KEY) {
      renderBadge();
      renderPage();
    }
  });
})();
