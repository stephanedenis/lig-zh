/* Lig-ZH demo. The font does the annotation; this file only drives the UI. */

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const esc = (value) => String(value ?? '').replace(/[&<>"']/g, (char) => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
}[char]));

const HAN = /[\u3400-\u9fff]/;
const CODE_RE = /^([a-züê]+)([1-5])([a-z]+)$/;
const PAGE_SIZE = 100;
const MODE_LABEL = {
  'char-code': 'Character \u2192 code',
  'code-char': 'Code \u2192 character',
  'en-word': 'Meaning \u2192 word',
};

const state = {
  view: 'read',
  lesson: '01',
  size: 44,
  plain: false,
  annotation: 'code',
  tableMode: 'words',
  query: '',
  level: 0,
  page: 0,
  quizMode: 'char-code',
  quiz: null,
  answered: false,
  score: 0,
  streak: 0,
  best: 0,
};

let lex = null;
let toastTimer = null;

function formatNum(value) {
  return new Intl.NumberFormat('en-US').format(value).replace(/,/g, ' ');
}

function toneClass(tone) {
  return `t${tone}`;
}

function codeHTML(code) {
  if (!code) return '<span class="code muted">?</span>';
  if (code === 'r') return '<span class="code"><span class="letter">r</span></span>';
  const match = CODE_RE.exec(code);
  if (!match) return `<span class="code">${esc(code)}</span>`;
  const [, syllable, tone, letter] = match;
  return `<span class="code"><span class="syl">${esc(syllable)}</span><span class="tone ${toneClass(tone)}">${tone}</span><span class="letter">${esc(letter)}</span></span>`;
}

function codeSeq(codes) {
  return `<span class="code-seq">${codes.map(codeHTML).join(' ')}</span>`;
}

function toast(message) {
  const node = $('#toast');
  node.textContent = message;
  node.classList.add('show');
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => node.classList.remove('show'), 2200);
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    toast(`Copied: ${text}`);
  } catch (error) {
    const area = document.createElement('textarea');
    area.value = text;
    area.setAttribute('readonly', '');
    area.style.position = 'fixed';
    area.style.opacity = '0';
    document.body.appendChild(area);
    area.select();
    try {
      document.execCommand('copy');
      toast(`Copied: ${text}`);
    } catch (fallbackError) {
      toast('Copy failed.');
    }
    area.remove();
  }
}

/* ---------- speech ---------- */

function pickVoice() {
  if (!('speechSynthesis' in window)) return null;
  const voices = window.speechSynthesis.getVoices();
  return voices.find((voice) => /^zh([-_]|$)/i.test(voice.lang))
    || voices.find((voice) => /chinese|mandarin/i.test(voice.name))
    || null;
}

function speakText(text, button) {
  if (!('speechSynthesis' in window)) {
    toast('Speech synthesis is not available in this browser.');
    return;
  }
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = 'zh-CN';
  utterance.rate = 0.82;
  utterance.pitch = 1;
  const voice = pickVoice();
  if (voice) utterance.voice = voice;
  if (button) {
    button.classList.add('speaking');
    utterance.onend = () => button.classList.remove('speaking');
    utterance.onerror = () => button.classList.remove('speaking');
  }
  window.speechSynthesis.speak(utterance);
}

/* ---------- views ---------- */

function showView(view) {
  const known = ['read', 'table', 'quiz', 'paste'];
  const target = known.includes(view) ? view : 'read';
  state.view = target;
  $$('[data-view]').forEach((section) => {
    section.hidden = section.dataset.view !== target;
  });
  $$('[data-view-target]').forEach((tab) => {
    tab.setAttribute('aria-selected', String(tab.dataset.viewTarget === target));
  });
  if (target === 'table') renderTable();
  if (target === 'quiz') {
    if (!state.quiz) newQuiz();
    else renderQuiz();
    renderScore();
  }
  if (target === 'paste') updateCoverage();
  if (target === 'read') renderLesson();
  if (window.location.hash !== `#${target}`) {
    window.history.replaceState(null, '', `#${target}`);
  }
  window.scrollTo(0, 0);
}

/* ---------- hero, stats, lessons ---------- */

function wordCodes(text) {
  const codes = [];
  let index = 0;
  while (index < text.length) {
    if (!HAN.test(text[index])) {
      index += 1;
      continue;
    }
    let matched = null;
    for (let length = Math.min(4, text.length - index); length >= 1; length -= 1) {
      const piece = text.slice(index, index + length);
      const word = lex.words.find((candidate) => candidate.w === piece && candidate.codes.length === length);
      if (word) {
        matched = word;
        break;
      }
    }
    if (matched) {
      codes.push(...matched.codes);
      index += matched.codes.length;
    } else {
      const info = lex.chars[text[index]];
      codes.push(info ? info.default : '');
      index += 1;
    }
  }
  return codes;
}

function setupHero() {
  const sample = '我是学生。';
  const codes = wordCodes(sample);
  $('#hero-code').innerHTML = codes.map(codeHTML).join(' ');
}

function setupStats() {
  const stats = lex.stats;
  const set = (selector, value) => { const node = $(selector); if (node) node.textContent = value; };
  set('#stat-chars', formatNum(stats.chars));
  set('#stat-words', formatNum(stats.words));
  set('#stat-codes', formatNum(stats.readings));
  set('#stat-rules', formatNum(stats.substitutions ?? stats.rules));
  set('#control-chars', formatNum(stats.chars));
}

function setupLessons() {
  const select = $('#lesson-select');
  select.innerHTML = lex.lessons.map((lesson) =>
    `<option value="${esc(lesson.id)}">HSK ${lesson.level} \u00b7 ${esc(lesson.title)}</option>`,
  ).join('');
  state.lesson = lex.lessons[0]?.id || '01';
  select.value = state.lesson;
  select.addEventListener('change', () => {
    state.lesson = select.value;
    renderLesson();
  });
}

function currentLesson() {
  return lex.lessons.find((lesson) => lesson.id === state.lesson) || lex.lessons[0];
}

function renderLesson() {
  const lesson = currentLesson();
  if (!lesson) return;
  $('#lesson-level').textContent = `HSK ${lesson.level}`;
  $('#reader-title').textContent = lesson.title;
  $('#lesson').innerHTML = lesson.lines.map((line) => `
    <div class="line">
      <div class="hanzi" lang="zh-Hans">${esc(line.zh)}</div>
      <div class="en">${esc(line.en)}</div>
      <button class="speak" type="button" data-speak="${esc(line.zh)}" aria-label="Listen: ${esc(line.zh)}">Listen</button>
    </div>
  `).join('');
  const speakAll = $('#speak-lesson');
  speakAll.onclick = () => {
    const text = lesson.lines.map((line) => line.zh).join(' ');
    speakText(text, speakAll);
  };
}

/* ---------- table ---------- */

function setupTable() {
  $('#table-query').addEventListener('input', (event) => {
    state.query = event.target.value.trim().toLowerCase();
    state.page = 0;
    renderTable();
  });
  $$('#table-level button').forEach((button) => {
    button.addEventListener('click', () => {
      state.level = Number(button.dataset.level);
      state.page = 0;
      $$('#table-level button').forEach((other) => {
        const active = other === button;
        other.classList.toggle('active', active);
        other.setAttribute('aria-pressed', String(active));
      });
      renderTable();
    });
  });
  $$('#table-mode button').forEach((button) => {
    button.addEventListener('click', () => {
      state.tableMode = button.dataset.tableMode;
      state.page = 0;
      $$('#table-mode button').forEach((other) => {
        const active = other === button;
        other.classList.toggle('active', active);
        other.setAttribute('aria-pressed', String(active));
      });
      renderTable();
    });
  });
  $('#table-prev').addEventListener('click', () => {
    state.page = Math.max(0, state.page - 1);
    renderTable();
  });
  $('#table-next').addEventListener('click', () => {
    state.page += 1;
    renderTable();
  });
}

function filteredWords() {
  const query = state.query;
  return lex.words.filter((word) => {
    if (state.level && word.lvl !== state.level) return false;
    if (!query) return true;
    return [word.w, word.py, word.k, word.codes.join(' '), word.en.join(' ')]
      .some((value) => value.toLowerCase().includes(query));
  });
}

function filteredChars() {
  const query = state.query;
  return Object.entries(lex.chars).filter(([char, info]) => {
    if (state.level && info.lvl !== state.level) return false;
    if (!query) return true;
    return [char, info.default, info.readings.join(' '), info.words.join(' ')]
      .some((value) => value.toLowerCase().includes(query));
  });
}

function wordRow(word) {
  const meaning = word.en[0] || '';
  const title = word.en.slice(1).join('; ');
  return `
    <tr>
      <td><span class="table-word" lang="zh-Hans">${esc(word.w)}</span></td>
      <td>${codeSeq(word.codes)} <button class="copy" type="button" data-copy="${esc(word.codes.join(' '))}" aria-label="Copy the code">copy</button></td>
      <td><span class="pinyin">${esc(word.py)}</span></td>
      <td><span class="meaning" title="${esc(title)}">${esc(meaning)}</span></td>
      <td><span class="level-tag">HSK ${word.lvl}</span></td>
    </tr>
  `;
}

function charRow([char, info]) {
  const words = info.words.slice(0, 6).map((key) => key.split('|')[0]).join(' \u00b7 ');
  return `
    <tr>
      <td><span class="table-word" lang="zh-Hans">${esc(char)}</span></td>
      <td>${codeHTML(info.default)} <button class="copy" type="button" data-copy="${esc(info.default)}" aria-label="Copy the code">copy</button></td>
      <td>${codeSeq(info.readings)}</td>
      <td><span class="meaning" lang="zh-Hans" title="${esc(info.words.join(' \u00b7 '))}">${esc(words)}</span></td>
      <td><span class="level-tag">HSK ${info.lvl}</span></td>
    </tr>
  `;
}

function renderTable() {
  const words = state.tableMode === 'words';
  const rows = words ? filteredWords() : filteredChars();
  const total = rows.length;
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  state.page = Math.min(Math.max(0, state.page), pages - 1);
  const start = state.page * PAGE_SIZE;
  const end = Math.min(start + PAGE_SIZE, total);
  const visible = rows.slice(start, end);

  $('#table-head').innerHTML = `<tr>${
    (words ? ['Word', 'Code', 'Pinyin', 'Meaning', 'Level'] : ['Character', 'Default', 'Readings', 'Words', 'Level'])
      .map((label) => `<th scope="col">${label}</th>`).join('')
  }</tr>`;

  $('#table-body').innerHTML = visible.length
    ? visible.map((row) => (words ? wordRow(row) : charRow(row))).join('')
    : `<tr><td colspan="5" class="muted">No match. Try another character, code or meaning.</td></tr>`;

  const countLabel = total
    ? `Showing ${formatNum(start + 1)}\u2013${formatNum(end)} of ${formatNum(total)} ${words ? 'words' : 'characters'}`
    : 'Nothing found';
  $('#table-count').textContent = countLabel;
  $('#table-prev').disabled = state.page <= 0;
  $('#table-next').disabled = state.page >= pages - 1;
}

/* ---------- quiz ---------- */

function loadQuizStats() {
  try {
    const saved = JSON.parse(window.localStorage.getItem('ligzh.quiz') || '{}');
    state.score = Number(saved.score) || 0;
    state.streak = Number(saved.streak) || 0;
    state.best = Number(saved.best) || 0;
  } catch (error) {
    /* Ignore broken storage. */
  }
}

function saveQuizStats() {
  try {
    window.localStorage.setItem('ligzh.quiz', JSON.stringify({
      score: state.score,
      streak: state.streak,
      best: state.best,
    }));
  } catch (error) {
    /* Storage can be unavailable. */
  }
}

function renderScore() {
  $('#quiz-score').textContent = String(state.score);
  $('#quiz-streak').textContent = String(state.streak);
  $('#quiz-best').textContent = String(state.best);
}

function pick(list) {
  return list[Math.floor(Math.random() * list.length)];
}

function shuffle(list) {
  const copy = [...list];
  for (let index = copy.length - 1; index > 0; index -= 1) {
    const other = Math.floor(Math.random() * (index + 1));
    [copy[index], copy[other]] = [copy[other], copy[index]];
  }
  return copy;
}

function setupQuiz() {
  loadQuizStats();
  renderScore();
  $$('#quiz-mode button').forEach((button) => {
    button.addEventListener('click', () => {
      state.quizMode = button.dataset.quizMode;
      $$('#quiz-mode button').forEach((other) => {
        const active = other === button;
        other.classList.toggle('active', active);
        other.setAttribute('aria-pressed', String(active));
      });
      newQuiz();
    });
  });
  $('#quiz-next').addEventListener('click', () => newQuiz());
  $('#quiz-reset').addEventListener('click', () => {
    state.score = 0;
    state.streak = 0;
    state.best = 0;
    saveQuizStats();
    renderScore();
    newQuiz();
    toast('Score reset.');
  });
}

function charPool() {
  return Object.entries(lex.chars)
    .filter(([, info]) => info.readings.length === 1)
    .map(([char, info]) => ({ char, info, code: info.default }));
}

function wordPool() {
  return lex.words.filter((word) => word.en.length && word.w.length);
}

function optionValues(pool, correct, valueOf) {
  const values = [valueOf(correct)];
  const seen = new Set(values);
  let guard = 0;
  while (values.length < 4 && guard < 500) {
    guard += 1;
    const candidate = pick(pool);
    const value = valueOf(candidate);
    if (!seen.has(value)) {
      seen.add(value);
      values.push(value);
    }
  }
  return shuffle(values);
}

function newQuiz() {
  if (!lex) return;
  state.answered = false;
  const mode = state.quizMode;
  let quiz;

  if (mode === 'char-code') {
    const pool = charPool();
    const entry = pick(pool);
    const answer = entry.code;
    const values = optionValues(pool, entry, (item) => item.code);
    quiz = {
      mode,
      answer,
      promptHTML: `<span class="question">Which code reads this character?</span><span class="char" lang="zh-Hans">${esc(entry.char)}</span>`,
      options: values.map((value) => ({ value, html: codeHTML(value) })),
      correctHTML: codeHTML(answer),
      explain: `The character <span lang="zh-Hans">${esc(entry.char)}</span> is read <code>${esc(answer)}</code>. The code is the pinyin, the tone digit, then the homophone letter.`,
    };
  } else if (mode === 'code-char') {
    const pool = charPool();
    const entry = pick(pool);
    const answer = entry.char;
    const values = optionValues(pool, entry, (item) => item.char);
    quiz = {
      mode,
      answer,
      promptHTML: `<span class="question">Which character is this code?</span><span class="code">${codeHTML(entry.code)}</span>`,
      options: values.map((value) => ({ value, html: `<span class="char" lang="zh-Hans">${esc(value)}</span>` })),
      correctHTML: `<span class="char" lang="zh-Hans">${esc(answer)}</span>`,
      explain: `The code <code>${esc(entry.code)}</code> reads <span lang="zh-Hans">${esc(answer)}</span>.`,
    };
  } else {
    const pool = wordPool();
    const entry = pick(pool);
    const answer = entry.w;
    const values = optionValues(pool, entry, (item) => item.w);
    quiz = {
      mode,
      answer,
      promptHTML: `<span class="question">Which word means this?</span><span class="en">${esc(entry.en[0])}</span>`,
      options: values.map((value) => ({ value, html: `<span class="char" lang="zh-Hans">${esc(value)}</span>` })),
      correctHTML: `<span class="char" lang="zh-Hans">${esc(answer)}</span>`,
      explain: `<span lang="zh-Hans">${esc(answer)}</span> (${esc(entry.py)}) means \u201c${esc(entry.en[0])}\u201d. Its code is ${codeSeq(entry.codes)}.`,
    };
  }

  state.quiz = quiz;
  renderQuiz();
}

function renderQuiz() {
  const quiz = state.quiz;
  if (!quiz) return;
  $('#quiz-mode-label').textContent = MODE_LABEL[quiz.mode];
  $('#quiz-prompt').innerHTML = quiz.promptHTML;
  $('#quiz-options').innerHTML = quiz.options.map((option) => `
    <button class="option" type="button" data-value="${esc(option.value)}" aria-label="${esc(option.value)}">${option.html}</button>
  `).join('');
  $('#quiz-feedback').innerHTML = '';
  $('#quiz-next').disabled = false;
  $$('#quiz-options .option').forEach((button) => {
    button.addEventListener('click', () => answerQuiz(button.dataset.value));
  });
  renderScore();
}

function answerQuiz(value) {
  const quiz = state.quiz;
  if (!quiz || state.answered) return;
  state.answered = true;
  const correct = value === quiz.answer;
  if (correct) {
    state.score += 1;
    state.streak += 1;
    state.best = Math.max(state.best, state.streak);
  } else {
    state.streak = 0;
  }
  saveQuizStats();
  $$('#quiz-options .option').forEach((button) => {
    button.disabled = true;
    if (button.dataset.value === quiz.answer) button.classList.add('correct');
    else if (button.dataset.value === value) button.classList.add('wrong');
  });
  $('#quiz-feedback').innerHTML = correct
    ? `<span class="ok">Correct.</span> ${quiz.explain}`
    : `<span class="no">Not quite.</span> The answer is ${quiz.correctHTML}. ${quiz.explain}`;
  renderScore();
}

/* ---------- paste ---------- */

const PASTE_SAMPLE = '我是学生。我喜欢喝茶，也喜欢看书。明天我去北京。';

function setupPaste() {
  const editor = $('#paste-editor');
  editor.setAttribute('data-placeholder', 'Paste or type Chinese here\u2026');
  editor.addEventListener('input', updateCoverage);
  editor.addEventListener('paste', (event) => {
    event.preventDefault();
    const text = (event.clipboardData || window.clipboardData).getData('text/plain');
    document.execCommand('insertText', false, text);
  });
  $('#paste-example').addEventListener('click', () => {
    editor.textContent = PASTE_SAMPLE;
    updateCoverage();
    editor.focus();
  });
  $('#paste-clear').addEventListener('click', () => {
    editor.textContent = '';
    updateCoverage();
    editor.focus();
  });
  updateCoverage();
}

function updateCoverage() {
  const editor = $('#paste-editor');
  if (!editor || !lex) return;
  const text = editor.textContent || '';
  const chars = [...text].filter((char) => HAN.test(char));
  const known = chars.filter((char) => lex.chars[char]);
  const unknown = [...new Set(chars.filter((char) => !lex.chars[char]))];
  const total = chars.length;
  const percentage = total ? Math.round((100 * known.length) / total) : 0;
  const coverage = $('#paste-coverage');
  coverage.innerHTML = total
    ? `Known <strong>${formatNum(known.length)}</strong> / ${formatNum(total)} characters (${percentage}%)`
    : '';
  const note = $('#paste-note');
  let html = 'Known characters get a code; unknown characters fall back to the system font. The <code>calt</code> rules use the 5 000 HSK words for polyphony.';
  if (unknown.length) {
    html += ` <span class="muted">Outside HSK 1\u20136: <span lang="zh-Hans">${unknown.slice(0, 24).map(esc).join(' ')}</span>${unknown.length > 24 ? ' \u2026' : ''}.</span>`;
  }
  note.innerHTML = html;
}

/* ---------- size and plain mode ---------- */

function applySize(value) {
  state.size = Number(value);
  document.documentElement.style.setProperty('--hanzi-size', `${state.size}px`);
  const output = $('#size-output');
  if (output) output.textContent = `${state.size} px`;
  const input = $('#size');
  if (input) input.value = String(state.size);
}

function applyPlain(value) {
  state.plain = Boolean(value);
  document.body.classList.toggle('plain', state.plain);
  const input = $('#plain');
  if (input) input.checked = state.plain;
}

/* ---------- annotation language ---------- */

const ANNOTATION_LABEL = {
  code: 'pinyin code',
  fr: 'French meaning',
  en: 'English meaning',
};

function applyAnnotation(value) {
  state.annotation = ['fr', 'en'].includes(value) ? value : 'code';
  document.body.dataset.annotation = state.annotation;
  $$('.annotation-switch button').forEach((button) => {
    const on = button.dataset.annotation === state.annotation;
    button.classList.toggle('active', on);
    button.setAttribute('aria-pressed', String(on));
  });
  const note = $('#annotation-note');
  if (note) note.textContent = ANNOTATION_LABEL[state.annotation];
}

/* ---------- boot ---------- */

function bind() {
  $$('[data-view-target]').forEach((tab) => {
    tab.addEventListener('click', () => showView(tab.dataset.viewTarget));
  });
  $$('[data-jump]').forEach((button) => {
    button.addEventListener('click', () => {
      const target = button.dataset.jump;
      if (target === 'paste') {
        showView('paste');
        $('#paste-editor').focus();
      } else if (target === 'how') {
        showView('read');
        $('#how').scrollIntoView({ behavior: 'smooth', block: 'start' });
      } else {
        showView('read');
        $('.read-grid').scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    });
  });
  $('#size').addEventListener('input', (event) => applySize(event.target.value));
  $('#plain').addEventListener('change', (event) => applyPlain(event.target.checked));
  $$('.annotation-switch button').forEach((button) => {
    button.addEventListener('click', () => applyAnnotation(button.dataset.annotation));
  });

  document.addEventListener('click', (event) => {
    const speak = event.target.closest('[data-speak]');
    if (speak) {
      speakText(speak.dataset.speak, speak);
      return;
    }
    const copy = event.target.closest('[data-copy]');
    if (copy) {
      event.preventDefault();
      copyText(copy.dataset.copy);
    }
  });

  window.addEventListener('hashchange', () => {
    showView(window.location.hash.replace('#', '') || 'read');
  });
}

async function init() {
  bind();
  try {
    const response = await fetch('dist/lexicon.json', { cache: 'no-cache' });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    lex = await response.json();
  } catch (error) {
    $('#main').innerHTML = `
      <div class="section-head" style="margin-top:3rem">
        <p class="eyebrow">Error</p>
        <h1>The lexicon could not be loaded.</h1>
        <p class="lede">${esc(error.message)}. Run <code>make build</code> and serve this folder over HTTP.</p>
      </div>`;
    return;
  }
  setupHero();
  setupStats();
  setupLessons();
  setupTable();
  setupQuiz();
  setupPaste();
  applySize(state.size);
  applyPlain(state.plain);
  applyAnnotation(state.annotation);
  newQuiz();
  showView(window.location.hash.replace('#', '') || 'read');
}

init();
