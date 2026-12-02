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

  function checkoutHref(items) {
    var lines = items.map(function (item) {
      var color = item.colorLabel ? ' (' + item.colorLabel + ')' : '';
      return '- ' + item.name + color + ' x ' + item.qty + ' — ' + money(item.price * item.qty);
    });
    var body = [
      'Hi Robi Report,',
      '',
      'I would like to order:',
      '',
      lines.join('\n'),
      '',
      'Subtotal: ' + money(subtotal(items)),
      '',
      'Name: ',
      'Shipping address: ',
      '',
      'Thanks!'
    ].join('\n');
    return 'mailto:matthew.robi@robireport.com?subject=' +
      encodeURIComponent('Order: Robi Report Shop') +
      '&body=' + encodeURIComponent(body);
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

  function renderPage() {
    var rootEl = document.getElementById('cart-root');
    if (!rootEl) return;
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
          '<p class="cart-summary-note">Checkout opens an email with this order. We reply to confirm payment and shipping.</p>' +
          '<a class="btn btn-primary btn-lg" id="cart-checkout" href="' + escapeHtml(checkoutHref(items)) + '">Checkout by email</a>' +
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

  function bindPage() {
    var rootEl = document.getElementById('cart-root');
    if (!rootEl || pageBound) return;
    pageBound = true;
    rootEl.addEventListener('click', onPageClick);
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
