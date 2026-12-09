'use strict';
const $ = id => document.getElementById(id);
const LANG_KEY = 'local-exam-lang';
const COPY = {
  zh: {
    title: '本地考试',
    loading: '正在载入试卷…',
    notStarted: '尚未开始',
    connecting: '正在连接本地服务…',
    retry: '重试保存',
    reload: '重新载入并核对',
    ready: '准备就绪',
    welcomeTitle: '按自己的节奏完成这次考试。',
    welcomeBody: '从点击开始到交卷，系统会记录总用时，并在交卷后显示。答题过程中不倒计时，也不自动交卷。刷新、关闭页面或停止服务，不会暂停已经开始的计时。考试过程中不显示标准答案；交卷后在本机显示对错和成绩。',
    start: '开始答题',
    single: '单项选择',
    optionsLabel: '答案选项',
    clear: '清除选择',
    mark: '标记复查',
    details: '记录把握与思路（可选）',
    confidence: '作答把握',
    unset: '未提供',
    sure: '确定',
    unsure: '犹豫',
    guess: '猜测',
    note: '备注',
    notePlaceholder: '仅记录思路，不影响作答',
    prev: '上一题',
    next: '下一题',
    card: '答题卡',
    legend: '实心：已答 · ○：未答 · ★：复查',
    submit: '结束并交卷',
    saveHint: '每次更改都会保存到本机。请确认上方显示「已保存」后再离开。',
    resultEyebrow: '本机成绩',
    submittedTitle: '已交卷',
    scoreLabel: '答对',
    elapsedLabel: '总用时',
    doneFine: '答卷保存在本机。交卷成功后，服务大约 5 分钟后关闭。关闭浏览器不会删除文件。',
    footer: '只在本机运行 · 数据保存在你指定的目录 · 文件不加密，不是防作弊系统',
    intro: '本卷 {n} 题，每题四个选项。点击开始进入第一题，交卷后显示总用时和成绩。',
    position: '第 {n} 题 / 共 {total} 题',
    progress: '已答 {answered} / {total}',
    counts: '未答 {open} 题 · 复查 {marked} 题',
    answered: '已答',
    unanswered: '未答',
    reviewMark: '，标记复查',
    questionLabel: '第{n}题，{state}{review}',
    saving: '正在保存…',
    saved: '已保存到本机',
    unsaved: '还有未保存的修改，请重试保存。',
    started: '已开始 · 已保存到本机',
    connected: '已连接 · 已恢复本机记录',
    submittedStatus: '已交卷 · 答对 {correct} / {total}',
    elapsedUnavailable: '用时记录不可用',
    hour: '小时',
    minute: '分',
    second: '秒',
    resultLine: '第 {n} 题 · {outcome}',
    resultDetail: '{stem} 你的答案 {yours}，正确答案 {correct}。',
    correct: '正确',
    incorrect: '错误',
    copyLabel: '复制答卷路径',
    copied: '答卷路径已复制。',
    copyFailed: '复制失败，请手动选择并复制上方路径。',
    keepUnsaved: '仍有未保存的修改，请先重试保存或处理版本冲突。',
    keepBeforeSubmit: '仍有未保存的修改，请先处理保存状态，再交卷。',
    retrying: '正在重试…',
    reloadConfirm: '重新载入会丢弃本页尚未保存的修改，并使用服务端最新答案。请先记下需要保留的修改。',
    submitConfirm: '确认交卷？{extra}交卷后答案将锁定，并显示本机成绩。',
    unansweredNote: '还有 {n} 题未答。',
    keptLocal: '；当前页面待保存的修改仍保留。',
    cannotConnect: '无法连接本地服务，请确认服务仍在运行后重试。',
    badPayload: '本地服务返回异常数据，请重试并查看服务终端。',
    genericError: '本地服务响应异常',
    pollConflict: '其他标签页已更改答案，请重新载入并核对。',
    pollFailed: '连接本地服务失败，请重试。',
    loadFailed: '连接失败，请确认本地服务仍在运行，再重试。',
    conflict_changed: '当前考试已改变，请刷新核对。',
    conflict_submitted: '已交卷，不能再修改。请刷新查看提交状态。',
    conflict_revision: '其他标签页已保存。这次修改未保存，请重新载入后核对。',
    conflict_started: '考试已经开始，请重新载入。',
    not_started: '请先开始考试。',
    bad_number: '题号无效。',
    bad_response: '作答字段无效。',
    bad_answer: '答案或把握程度无效。',
    bad_note: '复查标记或备注无效。备注最多 2000 字。',
    unknown_operation: '未知操作。',
    unsupported_body: '不支持这种请求。',
    body_too_large: '请求过大或为空。',
    bad_json: '请求格式无效。',
    not_found: '找不到该页面。',
    bad_host: '只接受本机访问。',
    bad_origin: '拒绝跨来源请求。',
    cross_site: '拒绝跨站请求。',
    bad_request: '只接受本页面发出的请求。',
    save_failed: '保存或导出失败，尚未确认。请保留页面并重试，同时查看服务终端和磁盘权限。',
  },
  en: {
    title: 'Local Exam',
    loading: 'Loading the paper…',
    notStarted: 'Not started',
    connecting: 'Connecting to the local server…',
    retry: 'Retry save',
    reload: 'Reload and review',
    ready: 'Ready',
    welcomeTitle: 'Take this exam at your own pace.',
    welcomeBody: 'Time is recorded from the moment you start until you submit, and shown after you submit. There is no countdown and no automatic submit. Refreshing, closing the page, or stopping the server does not pause time that has already started. Answer keys stay hidden during the exam. After you submit, this computer shows which answers were right and your score.',
    start: 'Start',
    single: 'Multiple choice',
    optionsLabel: 'Answer choices',
    clear: 'Clear choice',
    mark: 'Mark for review',
    details: 'Confidence and notes (optional)',
    confidence: 'Confidence',
    unset: 'Not set',
    sure: 'Sure',
    unsure: 'Unsure',
    guess: 'Guess',
    note: 'Note',
    notePlaceholder: 'Notes do not change your answer',
    prev: 'Previous',
    next: 'Next',
    card: 'Answer sheet',
    legend: 'Filled: answered · ○: unanswered · ★: review',
    submit: 'Submit',
    saveHint: 'Each change is saved on this computer. Wait until it says Saved before leaving.',
    resultEyebrow: 'Result',
    submittedTitle: 'Submitted',
    scoreLabel: 'Correct',
    elapsedLabel: 'Time',
    doneFine: 'Answer files stay on this computer. After a successful submit, the server closes in about 5 minutes. Closing the browser does not delete them.',
    footer: 'Runs only on this computer · Data stays in the folder you choose · Files are not encrypted and this is not an anti-cheating system',
    intro: 'This paper has {n} questions, with four choices each. Start to open the first question. Time and score appear after you submit.',
    position: 'Question {n} of {total}',
    progress: 'Answered {answered} / {total}',
    counts: 'Unanswered {open} · Review {marked}',
    answered: 'answered',
    unanswered: 'unanswered',
    reviewMark: ', marked for review',
    questionLabel: 'Question {n}, {state}{review}',
    saving: 'Saving…',
    saved: 'Saved on this computer',
    unsaved: 'Some changes are not saved. Retry the save.',
    started: 'Started · Saved on this computer',
    connected: 'Connected · Local record restored',
    submittedStatus: 'Submitted · {correct} / {total} correct',
    elapsedUnavailable: 'Time is unavailable',
    hour: 'h ',
    minute: 'm ',
    second: 's',
    resultLine: 'Question {n} · {outcome}',
    resultDetail: '{stem} Your answer: {yours}. Correct answer: {correct}.',
    correct: 'Correct',
    incorrect: 'Incorrect',
    copyLabel: 'Copy answer file path',
    copied: 'Answer file path copied.',
    copyFailed: 'Could not copy. Select the path above and copy it manually.',
    keepUnsaved: 'Some changes are not saved. Retry the save or resolve the conflict first.',
    keepBeforeSubmit: 'Some changes are not saved. Resolve the save state before submitting.',
    retrying: 'Retrying…',
    reloadConfirm: 'Reloading discards unsaved changes on this page and uses the latest answers on the server. Note anything you still need.',
    submitConfirm: 'Submit now? {extra}Your answers will be locked, and your score will appear on this computer.',
    unansweredNote: '{n} questions are still unanswered. ',
    keptLocal: ' Unsaved changes on this page are still here.',
    cannotConnect: 'Cannot reach the local server. Check that it is still running, then retry.',
    badPayload: 'The local server returned unexpected data. Retry and check the server terminal.',
    genericError: 'The local server returned an error',
    pollConflict: 'Another tab has changed the answers. Reload and review.',
    pollFailed: 'Lost the connection to the local server. Retry.',
    loadFailed: 'Could not connect. Check that the local server is still running, then retry.',
    conflict_changed: 'This exam has changed. Refresh and review.',
    conflict_submitted: 'This exam is already submitted and can no longer be changed. Refresh to see the result.',
    conflict_revision: 'Another tab has saved. This change was not saved. Reload and review.',
    conflict_started: 'The exam has already started. Reload.',
    not_started: 'Start the exam first.',
    bad_number: 'That question number is not valid.',
    bad_response: 'The answer fields are not valid.',
    bad_answer: 'The answer or confidence is not valid.',
    bad_note: 'The review mark or note is not valid. Notes can be at most 2,000 characters.',
    unknown_operation: 'Unknown action.',
    unsupported_body: 'This request is not supported.',
    body_too_large: 'The request is empty or too large.',
    bad_json: 'The request format is not valid.',
    not_found: 'That page was not found.',
    bad_host: 'Only this computer can open this page.',
    bad_origin: 'Cross-origin requests are refused.',
    cross_site: 'Cross-site requests are refused.',
    bad_request: 'Only requests from this page are accepted.',
    save_failed: 'Saving or export failed and has not been confirmed. Keep this page, retry, and check the server terminal and disk permissions.',
  },
};
let lang = initialLang();
let state, current = 0, drafts = {}, jobs = [], busy = false, failed = false, conflict = false;

function initialLang() {
  const saved = localStorage.getItem(LANG_KEY);
  if (saved === 'zh' || saved === 'en') return saved;
  return (navigator.language || '').toLowerCase().startsWith('zh') ? 'zh' : 'en';
}
function t(key, vars) {
  let text = COPY[lang][key] || COPY.zh[key] || key;
  if (vars) Object.entries(vars).forEach(([name, value]) => { text = text.replaceAll('{' + name + '}', value); });
  return text;
}
function applyCopy() {
  document.documentElement.lang = lang === 'zh' ? 'zh-CN' : 'en';
  document.title = 'Local Exam · ' + t('title');
  document.querySelectorAll('[data-i18n]').forEach(node => { node.textContent = t(node.dataset.i18n); });
  document.querySelectorAll('[data-i18n-placeholder]').forEach(node => { node.placeholder = t(node.dataset.i18nPlaceholder); });
  document.querySelectorAll('[data-i18n-aria]').forEach(node => { node.setAttribute('aria-label', t(node.dataset.i18nAria)); });
  for (const code of ['unset', 'sure', 'unsure', 'guess']) {
    const option = $('confidence').querySelector(`option[value="${code}"]`);
    if (option) option.textContent = t(code);
  }
  $('lang-zh').setAttribute('aria-pressed', String(lang === 'zh'));
  $('lang-en').setAttribute('aria-pressed', String(lang === 'en'));
}
function setLang(next) {
  if (next !== 'zh' && next !== 'en') return;
  lang = next;
  localStorage.setItem(LANG_KEY, next);
  applyCopy();
  if (state) render();
}
function legacyConfidence(value) {
  return {未提供: 'unset', 确定: 'sure', 犹豫: 'unsure', 猜测: 'guess'}[value] || value || 'unset';
}

async function copyPath(text) {
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return;
    }
  } catch {}
  const field = document.createElement('textarea');
  field.value = text;
  field.setAttribute('readonly', '');
  field.style.position = 'fixed';
  field.style.opacity = '0';
  document.body.append(field);
  field.select();
  const ok = document.execCommand('copy');
  field.remove();
  if (!ok) throw new Error('copy failed');
}
function message(text, error = false) {
  $('save').textContent = text;
  $('savebar').classList.toggle('error', error);
  $('retry').hidden = !failed || conflict;
  $('reload').hidden = !conflict;
}
function errorText(error) {
  const code = error && error.code;
  if (code && COPY[lang][code]) return t(code);
  return (error && error.message) || t('genericError');
}
async function api(path, body) {
  let res, data;
  try {
    res = await fetch('/api/' + path, body === undefined ? {
      cache: 'no-store',
      headers: {'X-Exam-Lang': lang},
    } : {
      method: 'POST',
      headers: {'Content-Type': 'application/json', 'X-Exam-Request': '1', 'X-Exam-Lang': lang},
      body: JSON.stringify(body),
    });
  } catch {
    throw new Error(t('cannotConnect'));
  }
  try {
    data = await res.json();
  } catch {
    throw new Error(t('badPayload'));
  }
  if (!res.ok) {
    const error = new Error(t(data.error) || data.error || t('genericError'));
    error.code = data.error;
    error.conflict = res.status === 409;
    throw error;
  }
  return data;
}
function accept(next) { state = next; }
function blank() { return {letter: null, confidence: 'unset', note: '', marked: false}; }
function response(number) {
  const saved = drafts[number] || blank();
  return {
    letter: saved.letter,
    confidence: legacyConfidence(saved.confidence),
    note: saved.note,
    marked: saved.marked,
  };
}
function counts() {
  let answered = 0, marked = 0;
  state.questions.forEach(question => {
    if (response(question.number).letter) answered++;
    if (response(question.number).marked) marked++;
  });
  return {answered, marked};
}
function updateCard() {
  const tally = counts();
  $('progress').textContent = t('progress', {answered: tally.answered, total: state.questions.length});
  $('counts').textContent = t('counts', {open: state.questions.length - tally.answered, marked: tally.marked});
  $('numbers').replaceChildren();
  for (const question of state.questions) {
    const saved = response(question.number);
    const button = document.createElement('button');
    button.textContent = `${question.number}${saved.marked ? '★' : saved.letter ? '' : '○'}`;
    button.ariaLabel = t('questionLabel', {
      n: question.number,
      state: saved.letter ? t('answered') : t('unanswered'),
      review: saved.marked ? t('reviewMark') : '',
    });
    button.className = (saved.letter ? 'answered ' : '') + (question.number === current + 1 ? 'current' : '');
    button.onclick = () => { current = question.number - 1; renderQuestion(); };
    $('numbers').append(button);
  }
}
function renderQuestion() {
  const question = state.questions[current];
  const saved = response(question.number);
  $('position').textContent = t('position', {n: question.number, total: state.questions.length});
  $('stem').textContent = question.stem;
  $('options').replaceChildren();
  for (const option of question.options) {
    const label = document.createElement('label');
    label.className = 'option';
    const input = document.createElement('input');
    input.type = 'radio';
    input.name = 'answer';
    input.value = option.letter;
    input.checked = saved.letter === option.letter;
    input.onchange = () => edit({letter: option.letter});
    const letter = document.createElement('b');
    letter.textContent = option.letter;
    const text = document.createElement('span');
    text.textContent = option.text;
    label.append(input, letter, text);
    $('options').append(label);
  }
  $('marked').checked = saved.marked;
  $('confidence').value = saved.confidence;
  $('note').value = saved.note;
  $('prev').disabled = current === 0;
  $('next').disabled = current === state.questions.length - 1;
  updateCard();
}
function formatElapsed(value) {
  if (typeof value !== 'number' || !Number.isFinite(value) || value < 0) return t('elapsedUnavailable');
  const seconds = Math.floor(value);
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor(seconds % 3600 / 60);
  return `${hours ? hours + t('hour') : ''}${minutes}${t('minute')}${seconds % 60}${t('second')}`;
}
function outcomeText(outcome) {
  return {correct: t('correct'), incorrect: t('incorrect'), unanswered: t('unanswered')}[outcome] || t('unanswered');
}
function renderSubmission() {
  jobs = [];
  failed = false;
  conflict = false;
  const score = state.score || {correct: 0, total: state.questions.length};
  $('score').textContent = `${score.correct} / ${score.total}`;
  $('elapsed').textContent = formatElapsed(state.elapsed_seconds);
  $('results').replaceChildren();
  for (const question of state.questions) {
    const row = document.createElement('div');
    row.className = 'result ' + (question.outcome || 'unanswered');
    const title = document.createElement('strong');
    title.textContent = t('resultLine', {n: question.number, outcome: outcomeText(question.outcome)});
    const detail = document.createElement('p');
    detail.textContent = t('resultDetail', {
      stem: question.stem,
      yours: question.user_letter || t('unanswered'),
      correct: question.correct_letter,
    });
    row.append(title, detail);
    $('results').append(row);
  }
  $('files').replaceChildren();
  $('copy-status').textContent = '';
  for (const [index, path] of state.files.entries()) {
    const row = document.createElement('div');
    row.className = 'pathrow';
    const pathText = document.createElement('div');
    pathText.className = 'path';
    pathText.textContent = path;
    row.append(pathText);
    if (index === 0) {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'copy-path';
      button.setAttribute('aria-label', t('copyLabel'));
      button.title = t('copyLabel');
      const icon = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      icon.setAttribute('viewBox', '0 0 24 24');
      icon.setAttribute('aria-hidden', 'true');
      const back = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
      back.setAttribute('x', '8');
      back.setAttribute('y', '3');
      back.setAttribute('width', '13');
      back.setAttribute('height', '15');
      back.setAttribute('rx', '2');
      const front = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      front.setAttribute('d', 'M16 21H5a2 2 0 0 1-2-2V8');
      icon.append(back, front);
      button.append(icon);
      button.onclick = async () => {
        try {
          await copyPath(path);
          $('copy-status').textContent = t('copied');
        } catch {
          $('copy-status').textContent = t('copyFailed');
        }
      };
      row.append(button);
    }
    $('files').append(row);
  }
  message(t('submittedStatus', score));
}
function render() {
  const ready = state.status === 'ready';
  const done = state.status === 'submitted';
  $('batch').textContent = state.title;
  $('welcome').hidden = !ready;
  $('exam').hidden = ready || done;
  $('done').hidden = !done;
  if (ready) $('intro').textContent = t('intro', {n: state.questions.length});
  else if (done) renderSubmission();
  else renderQuestion();
}
function edit(change) {
  if (conflict || state.status !== 'in_progress') return;
  const number = current + 1;
  drafts[number] = {...response(number), ...change};
  jobs.push({number, response: {...drafts[number]}});
  updateCard();
  if (change.letter !== undefined) renderQuestion();
  message(failed ? t('unsaved') : t('saving'), failed);
  pump();
}
async function pump() {
  if (busy || failed || !jobs.length) return;
  busy = true;
  try {
    while (jobs.length) {
      const job = jobs[0];
      const next = await api('answer', {...job, attempt_id: state.attempt_id, revision: state.revision});
      accept(next);
      jobs.shift();
      if (state.status === 'submitted') {
        render();
        break;
      }
    }
    if (state.status === 'in_progress') message(t('saved'));
  } catch (error) {
    failed = true;
    conflict = !!error.conflict;
    message(errorText(error) + t('keptLocal'), true);
  } finally {
    busy = false;
  }
}
async function action(name) {
  if (busy || jobs.length || failed) {
    message(t('keepUnsaved'), true);
    return;
  }
  try {
    const next = await api(name, {attempt_id: state.attempt_id, revision: state.revision});
    accept(next);
    drafts = structuredClone(next.responses);
    render();
    if (name === 'start') message(t('started'));
  } catch (error) {
    failed = true;
    conflict = !!error.conflict;
    message(errorText(error), true);
  }
}

$('lang-zh').onclick = () => setLang('zh');
$('lang-en').onclick = () => setLang('en');
$('start').onclick = () => action('start');
$('prev').onclick = () => { current--; renderQuestion(); };
$('next').onclick = () => { current++; renderQuestion(); };
$('clear').onclick = () => edit({letter: null});
$('marked').onchange = () => edit({marked: $('marked').checked});
$('confidence').onchange = () => edit({confidence: $('confidence').value});
$('note').oninput = () => edit({note: $('note').value});
$('retry').onclick = async () => {
  failed = false;
  conflict = false;
  message(t('retrying'));
  if (jobs.length) await pump();
  else await load();
};
$('reload').onclick = () => {
  if (confirm(t('reloadConfirm'))) location.reload();
};
$('submit').onclick = () => {
  if (busy || jobs.length || failed) {
    message(t('keepBeforeSubmit'), true);
    return;
  }
  const unanswered = state.questions.length - counts().answered;
  const extra = unanswered ? t('unansweredNote', {n: unanswered}) : '';
  if (confirm(t('submitConfirm', {extra}))) action('submit');
};

async function load() {
  try {
    const next = await api('state');
    accept(next);
    drafts = structuredClone(next.responses);
    failed = false;
    conflict = false;
    render();
    if (next.status !== 'submitted') message(t('connected'));
  } catch (error) {
    failed = true;
    message(errorText(error) || t('loadFailed'), true);
  }
}
setInterval(async () => {
  if (!state || busy || jobs.length || failed || state.status !== 'in_progress') return;
  busy = true;
  try {
    const next = await api('state');
    if (next.status === 'submitted') {
      accept(next);
      drafts = structuredClone(next.responses);
      render();
    } else if (next.revision !== state.revision) {
      failed = true;
      conflict = true;
      message(t('pollConflict'), true);
    } else accept(next);
  } catch (error) {
    failed = true;
    message(errorText(error) || t('pollFailed'), true);
  } finally {
    busy = false;
    if (jobs.length) pump();
  }
}, 2000);
window.addEventListener('beforeunload', event => {
  if (state?.status === 'in_progress' || jobs.length) {
    event.preventDefault();
    event.returnValue = '';
  }
});
applyCopy();
load();
