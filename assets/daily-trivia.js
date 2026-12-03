(function (factory) {
  var api = factory();
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
  if (typeof document !== 'undefined') {
    api.mount(document.currentScript);
  }
})(function () {
  var CLOSED_KEY = 'robi-daily-trivia-closed';
  var PROGRESS_KEY = 'robi-daily-trivia-progress';
  var SESSION_OPEN_KEY = 'robi-daily-trivia-session-open';
  var SESSION_CLOSED_KEY = 'robi-daily-trivia-session-closed';
  var EMPTY_MESSAGE = 'New trivia drops tomorrow, check back then';

  function pacificDateKey(now) {
    var parts = new Intl.DateTimeFormat('en-US', {
      timeZone: 'America/Los_Angeles',
      year: 'numeric',
      month: '2-digit',
      day: '2-digit'
    }).formatToParts(now);
    var year = '';
    var month = '';
    var day = '';
    parts.forEach(function (part) {
      if (part.type === 'year') year = part.value;
      if (part.type === 'month') month = part.value;
      if (part.type === 'day') day = part.value;
    });
    return year + '-' + month + '-' + day;
  }

  function hashSeed(text) {
    var hash = 2166136261;
    for (var i = 0; i < text.length; i += 1) {
      hash ^= text.charCodeAt(i);
      hash = Math.imul(hash, 16777619);
    }
    return hash >>> 0;
  }

  function mulberry32(seed) {
    var value = seed >>> 0;
    return function () {
      value |= 0;
      value = (value + 0x6D2B79F5) | 0;
      var mixed = Math.imul(value ^ (value >>> 15), 1 | value);
      mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed)) ^ mixed;
      return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
    };
  }

  function shuffleOptions(options, seedKey) {
    var rng = mulberry32(hashSeed(seedKey));
    var copy = options.slice();
    for (var i = copy.length - 1; i > 0; i -= 1) {
      var swap = Math.floor(rng() * (i + 1));
      var hold = copy[i];
      copy[i] = copy[swap];
      copy[swap] = hold;
    }
    return copy;
  }

  function prepareQuestions(list, dateKey) {
    return list.map(function (item, index) {
      return {
        question: item.question,
        answer: item.answer,
        explanation: item.explanation,
        options: shuffleOptions(item.options, dateKey + '#' + index)
      };
    });
  }

  function scoreMessage(correct, total) {
    if (correct === total) return 'Perfect. You know the league.';
    if (correct >= 7) return 'Strong. That is a real basketball fan.';
    if (correct >= 4) return 'Solid. A few of those were tough.';
    return 'Rough night. Tomorrow is a new set.';
  }

  function countCorrect(questions, picks) {
    var correct = 0;
    questions.forEach(function (item, index) {
      if (picks[index] === item.answer) correct += 1;
    });
    return correct;
  }

  function readStorage(storage, key) {
    try {
      return storage.getItem(key);
    } catch (err) {
      return null;
    }
  }

  function writeStorage(storage, key, value) {
    try {
      if (value === null) storage.removeItem(key);
      else storage.setItem(key, value);
    } catch (err) {
      return;
    }
  }

  function mount(scriptEl) {
    if (!document.body || document.getElementById('daily-trivia')) return;

    var base = '/assets/';
    if (scriptEl && scriptEl.src) {
      base = scriptEl.src.replace(/daily-trivia\.js(?:\?.*)?$/, '');
    }

    var style = document.createElement('link');
    style.rel = 'stylesheet';
    style.href = base + 'daily-trivia.css';
    document.head.appendChild(style);

    var root = document.createElement('aside');
    root.id = 'daily-trivia';
    root.className = 'daily-trivia';
    root.setAttribute('aria-label', 'Daily NBA trivia');
    document.body.appendChild(root);

    var dateKey = todayKey();
    var questions = [];
    var picks = [];
    var index = 0;
    var done = false;
    var mode = 'question';

    function todayKey() {
      var params = new URLSearchParams(window.location.search);
      var override = params.get('triviaDate');
      if (override && /^\d{4}-\d{2}-\d{2}$/.test(override)) return override;
      return pacificDateKey(new Date());
    }

    function dayClosed() {
      return readStorage(localStorage, CLOSED_KEY) === dateKey;
    }

    function showTab() {
      root.classList.add('is-tab');
      var panel = root.querySelector('.daily-trivia-panel');
      var tab = root.querySelector('.daily-trivia-tab');
      if (panel) panel.hidden = true;
      if (tab) {
        tab.hidden = false;
        tab.setAttribute('aria-expanded', 'false');
      }
      window.requestAnimationFrame(syncPageSpace);
    }

    function showPanel() {
      root.classList.remove('is-tab');
      var panel = root.querySelector('.daily-trivia-panel');
      var tab = root.querySelector('.daily-trivia-tab');
      if (panel) panel.hidden = false;
      if (tab) {
        tab.hidden = true;
        tab.setAttribute('aria-expanded', 'true');
      }
      window.requestAnimationFrame(syncPageSpace);
    }

    function initialOpen() {
      // Default minimized on every viewport so the dock never covers footer or headings.
      if (dayClosed() || readStorage(sessionStorage, SESSION_CLOSED_KEY) === dateKey) return false;
      return readStorage(sessionStorage, SESSION_OPEN_KEY) === dateKey;
    }

    function syncPageSpace() {
      var space = 0;
      if (root.classList.contains('is-tab')) {
        var tab = root.querySelector('.daily-trivia-tab');
        space = tab ? Math.ceil(tab.getBoundingClientRect().height) + 28 : 72;
      } else {
        var panel = root.querySelector('.daily-trivia-panel');
        space = panel ? Math.ceil(panel.getBoundingClientRect().height) + 28 : 240;
      }
      document.documentElement.style.setProperty('--robi-trivia-space', space + 'px');
    }

    function collapseForSession() {
      writeStorage(sessionStorage, SESSION_CLOSED_KEY, dateKey);
      writeStorage(sessionStorage, SESSION_OPEN_KEY, null);
      showTab();
      var tab = root.querySelector('.daily-trivia-tab');
      if (tab && tab.focus) tab.focus({ preventScroll: true });
    }

    function closeForDay() {
      writeStorage(localStorage, CLOSED_KEY, dateKey);
      writeStorage(sessionStorage, SESSION_CLOSED_KEY, dateKey);
      writeStorage(sessionStorage, SESSION_OPEN_KEY, null);
      showTab();
      var tab = root.querySelector('.daily-trivia-tab');
      if (tab && tab.focus) tab.focus({ preventScroll: true });
    }

    function reopen() {
      if (!dayClosed()) {
        writeStorage(sessionStorage, SESSION_OPEN_KEY, dateKey);
        writeStorage(sessionStorage, SESSION_CLOSED_KEY, null);
      }
      showPanel();
      var heading = root.querySelector('.daily-trivia-question, .daily-trivia-score, .daily-trivia-note');
      if (heading) heading.setAttribute('tabindex', '-1');
      if (heading && heading.focus) heading.focus({ preventScroll: true });
    }

    function loadProgress() {
      var raw = readStorage(localStorage, PROGRESS_KEY);
      if (!raw) return;
      try {
        var saved = JSON.parse(raw);
        if (!saved || saved.date !== dateKey || !Array.isArray(saved.picks)) return;
        if (saved.picks.length !== questions.length) return;
        picks = saved.picks.slice();
        done = Boolean(saved.done);
        index = Math.min(Math.max(saved.index || 0, 0), questions.length - 1);
        mode = saved.mode === 'review' || saved.mode === 'result' || saved.mode === 'question' ? saved.mode : 'question';
        if (done && mode === 'question') mode = 'result';
      } catch (err) {
        return;
      }
    }

    function saveProgress() {
      writeStorage(localStorage, PROGRESS_KEY, JSON.stringify({
        date: dateKey,
        picks: picks,
        done: done,
        index: index,
        mode: mode
      }));
    }

    function render() {
      var open = !root.classList.contains('is-tab');
      root.innerHTML = '';

      var tab = document.createElement('button');
      tab.type = 'button';
      tab.className = 'daily-trivia-tab';
      tab.textContent = 'Daily Trivia';
      tab.setAttribute('aria-expanded', open ? 'true' : 'false');
      tab.setAttribute('aria-controls', 'daily-trivia-panel');
      tab.hidden = open;
      tab.addEventListener('click', reopen);
      root.appendChild(tab);

      var panel = document.createElement('div');
      panel.id = 'daily-trivia-panel';
      panel.className = 'daily-trivia-panel';
      panel.hidden = !open;
      root.appendChild(panel);

      var top = document.createElement('div');
      top.className = 'daily-trivia-top';
      var kicker = document.createElement('p');
      kicker.className = 'daily-trivia-kicker';
      kicker.textContent = 'Daily NBA Trivia';
      var controls = document.createElement('div');
      controls.className = 'daily-trivia-controls';
      var hide = document.createElement('button');
      hide.type = 'button';
      hide.className = 'daily-trivia-icon';
      hide.textContent = 'Hide';
      hide.setAttribute('aria-label', 'Collapse daily trivia');
      hide.addEventListener('click', collapseForSession);
      var close = document.createElement('button');
      close.type = 'button';
      close.className = 'daily-trivia-icon';
      close.textContent = 'X';
      close.setAttribute('aria-label', 'Close daily trivia');
      close.addEventListener('click', closeForDay);
      controls.appendChild(hide);
      controls.appendChild(close);
      top.appendChild(kicker);
      top.appendChild(controls);
      panel.appendChild(top);

      if (!questions.length) {
        var empty = document.createElement('p');
        empty.className = 'daily-trivia-note';
        empty.textContent = root.getAttribute('data-trivia-error') === 'load' ? 'Trivia could not load.' : EMPTY_MESSAGE;
        panel.appendChild(empty);
        window.requestAnimationFrame(syncPageSpace);
        return;
      }

      if (mode === 'result') {
        renderResult(panel);
        window.requestAnimationFrame(syncPageSpace);
        return;
      }

      renderQuestion(panel);
      window.requestAnimationFrame(syncPageSpace);
    }

    function renderResult(panel) {
      var correct = countCorrect(questions, picks);
      var score = document.createElement('h2');
      score.className = 'daily-trivia-score';
      score.textContent = 'You got ' + correct + ' of ' + questions.length;
      var message = document.createElement('p');
      message.className = 'daily-trivia-message';
      message.textContent = scoreMessage(correct, questions.length);
      var note = document.createElement('p');
      note.className = 'daily-trivia-note';
      note.textContent = 'Play again tomorrow.';
      var review = document.createElement('button');
      review.type = 'button';
      review.className = 'daily-trivia-next';
      review.textContent = 'Review answers';
      review.addEventListener('click', function () {
        mode = 'review';
        index = 0;
        saveProgress();
        render();
      });
      panel.appendChild(score);
      panel.appendChild(message);
      panel.appendChild(note);
      panel.appendChild(review);
    }

    function renderQuestion(panel) {
      var item = questions[index];
      var pick = picks[index];
      var locked = mode === 'review' || pick !== null;
      var progress = document.createElement('p');
      progress.className = 'daily-trivia-progress';
      progress.textContent = (mode === 'review' ? 'Review ' : 'Question ') + (index + 1) + ' of ' + questions.length;
      var heading = document.createElement('h2');
      heading.className = 'daily-trivia-question';
      heading.textContent = item.question;
      var options = document.createElement('div');
      options.className = 'daily-trivia-options';
      options.setAttribute('role', 'group');
      options.setAttribute('aria-label', 'Answer choices');

      item.options.forEach(function (option) {
        var button = document.createElement('button');
        button.type = 'button';
        button.className = 'daily-trivia-option';
        button.textContent = option;
        if (locked) {
          button.disabled = true;
          if (option === item.answer) button.classList.add('is-correct');
          if (pick && option === pick && pick !== item.answer) button.classList.add('is-wrong');
        } else {
          button.addEventListener('click', function () {
            picks[index] = option;
            saveProgress();
            render();
            var next = root.querySelector('.daily-trivia-next');
            if (next && next.focus) next.focus({ preventScroll: true });
          });
        }
        options.appendChild(button);
      });

      panel.appendChild(progress);
      panel.appendChild(heading);
      panel.appendChild(options);
      window.requestAnimationFrame(syncPageSpace);

      if (!locked) return;

      var feedback = document.createElement('p');
      feedback.className = 'daily-trivia-feedback';
      feedback.setAttribute('aria-live', 'polite');
      if (pick === item.answer) {
        feedback.textContent = 'Correct. ' + item.explanation;
      } else {
        feedback.textContent = 'The answer is ' + item.answer + '. ' + item.explanation;
      }
      panel.appendChild(feedback);

      var next = document.createElement('button');
      next.type = 'button';
      next.className = 'daily-trivia-next';
      if (mode === 'review' && index === questions.length - 1) next.textContent = 'Back to score';
      else if (index === questions.length - 1) next.textContent = 'See score';
      else next.textContent = 'Next';
      next.addEventListener('click', function () {
        if (mode === 'review' && index === questions.length - 1) {
          mode = 'result';
        } else if (index === questions.length - 1) {
          done = true;
          mode = 'result';
        } else {
          index += 1;
        }
        saveProgress();
        render();
      });
      var controls = panel.querySelector('.daily-trivia-controls');
      if (controls) controls.insertBefore(next, controls.firstChild);
      else panel.appendChild(next);
    }

    document.addEventListener('keydown', function (event) {
      if (event.key !== 'Escape') return;
      if (root.classList.contains('is-tab')) return;
      if (!root.contains(document.activeElement)) return;
      event.preventDefault();
      closeForDay();
    });

    if (!initialOpen()) showTab();
    else showPanel();
    window.addEventListener('resize', syncPageSpace);

    fetch(base + 'data/trivia.json', { credentials: 'same-origin' })
      .then(function (response) {
        if (!response.ok) throw new Error('trivia load failed');
        return response.json();
      })
      .then(function (data) {
        var list = data && Array.isArray(data[dateKey]) ? data[dateKey] : [];
        questions = prepareQuestions(list, dateKey);
        picks = questions.map(function () { return null; });
        loadProgress();
        render();
        window.requestAnimationFrame(syncPageSpace);
      })
      .catch(function () {
        questions = [];
        root.setAttribute('data-trivia-error', 'load');
        render();
        window.requestAnimationFrame(syncPageSpace);
      });
  }

  return {
    pacificDateKey: pacificDateKey,
    shuffleOptions: shuffleOptions,
    prepareQuestions: prepareQuestions,
    scoreMessage: scoreMessage,
    countCorrect: countCorrect,
    emptyMessage: EMPTY_MESSAGE,
    mount: mount
  };
});
