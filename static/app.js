(function () {
  var state = { lang: 'en', history: [], view: null };
  var STARTERS = {
    en: ['How much is a monthly pass?', 'What if the dock is full?', 'Can I ride on the pavement?', 'How long are routes kept?'],
    ar: ['بكم الاشتراك الشهري؟', 'لو الحوض مليان أعمل إيه؟', 'ينفع أمشي على الرصيف؟', 'المسارات بتتحفظ قد إيه؟']
  };
  var thread = document.getElementById('thread');
  var passages = document.getElementById('passages');
  var starters = document.getElementById('starters');

  function i18n() {
    document.documentElement.lang = state.lang;
    document.documentElement.dir = state.lang === 'ar' ? 'rtl' : 'ltr';
    var attr = state.lang === 'ar' ? 'data-ar' : 'data-en';
    [].forEach.call(document.querySelectorAll('[data-en]'), function (el) { el.textContent = el.getAttribute(attr); });
    document.querySelectorAll('.lang button').forEach(function (b) { b.classList.toggle('on', b.dataset.lang === state.lang); });
    starters.innerHTML = '';
    STARTERS[state.lang].forEach(function (s) {
      var b = document.createElement('button');
      b.type = 'button';
      b.textContent = s;
      b.addEventListener('click', function () { ask(s); });
      starters.appendChild(b);
    });
  }

  function bubble(text, kind) {
    var d = document.createElement('div');
    d.className = 'msg ' + kind;
    d.textContent = text;
    thread.appendChild(d);
    thread.scrollTop = thread.scrollHeight;
    return d;
  }

  function showPassages(list) {
    passages.innerHTML = '';
    if (!list.length) {
      var p = document.createElement('p');
      p.className = 'empty';
      p.setAttribute('data-en', 'Nothing was close enough, so the chat said it does not know.');
      p.setAttribute('data-ar', 'مفيش حاجة كانت قريبة كفاية، فالمحادثة قالت إنها مش عارفة.');
      p.textContent = p.getAttribute(state.lang === 'ar' ? 'data-ar' : 'data-en');
      passages.appendChild(p);
      return;
    }
    list.forEach(function (item, i) {
      var box = document.createElement('div');
      box.className = 'passage' + (i === 0 ? ' hot' : '');
      var h = document.createElement('h3');
      h.textContent = item.title;
      var sc = document.createElement('span');
      sc.className = 'score';
      sc.textContent = item.score.toFixed(2);
      var topic = document.createElement('div');
      topic.className = 'topic';
      topic.textContent = item.topic;
      var p = document.createElement('p');
      p.textContent = item.text;
      box.appendChild(sc);
      box.appendChild(h);
      box.appendChild(topic);
      box.appendChild(p);
      box.addEventListener('click', function () {
        passages.querySelectorAll('.passage').forEach(function (x) { x.classList.remove('hot'); });
        box.classList.add('hot');
      });
      passages.appendChild(box);
    });
  }

  function ask(question) {
    bubble(question, 'you');
    state.history.push(question);
    bubble('…', 'bot');
    var pending = thread.lastChild;
    fetch('/api/ask', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: question, history: state.history.slice(-3) })
    }).then(function (r) { return r.json(); }).then(function (res) {
      pending.remove();
      if (res.refused) {
        var d = bubble(state.lang === 'ar'
          ? 'مفيش مدخل في الدليل بيجاوب على السؤال ده، فمش هخمّن.'
          : 'No entry in the handbook answers that, so I am not going to guess.', 'bot none');
      } else {
        var d2 = bubble(res.answer, 'bot');
        var cites = document.createElement('div');
        cites.className = 'cites';
        res.passages.forEach(function (p, i) {
          var b = document.createElement('button');
          b.type = 'button';
          b.textContent = '[' + (i + 1) + '] ' + p.title;
          b.addEventListener('click', function () {
            var target = passages.children[i];
            if (target) { target.click(); target.scrollIntoView({ block: 'nearest' }); }
          });
          cites.appendChild(b);
        });
        d2.appendChild(cites);
      }
      showPassages(res.passages || []);
    });
  }

  document.getElementById('ask').addEventListener('submit', function (e) {
    e.preventDefault();
    var input = document.getElementById('q');
    var v = input.value.trim();
    if (!v) return;
    input.value = '';
    ask(v);
  });
  document.querySelectorAll('.lang button').forEach(function (b) {
    b.addEventListener('click', function () { state.lang = b.dataset.lang; i18n(); });
  });

  fetch('/api/results').then(function (r) { return r.json(); }).then(function (res) {
    if (!res || res.questions === undefined) return;
    var el = document.getElementById('stats');
    el.setAttribute('data-en', res.questions + ' written questions: right entry first ' + Math.round(res.top1_rate * 100) + '%, in the top three ' + Math.round(res.in_top3_rate * 100) + '%, off-topic questions refused ' + res.correctly_refused + ' of ' + res.off_topic_questions + ', ' + res.mean_ms + ' ms an answer.');
    el.setAttribute('data-ar', res.questions + ' سؤال مكتوب: المدخل الصح أول مرة ' + Math.round(res.top1_rate * 100) + '٪، وفي التلاتة الأوائل ' + Math.round(res.in_top3_rate * 100) + '٪، والأسئلة اللي بره الدليل اترفضت ' + res.correctly_refused + ' من ' + res.off_topic_questions + '، ' + res.mean_ms + ' مللي ثانية للسؤال.');
    el.textContent = el.getAttribute('data-en');
  });

  i18n();
})();
