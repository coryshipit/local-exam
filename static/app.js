'use strict';
const $ = id => document.getElementById(id);
let state, current = 0, drafts = {}, jobs = [], busy = false, failed = false, conflict = false;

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

async function api(path, body) {
  let res, data;
  try {
    res = await fetch('/api/' + path, body === undefined ? {cache: 'no-store'} : {
      method: 'POST',
      headers: {'Content-Type': 'application/json', 'X-Exam-Request': '1'},
      body: JSON.stringify(body),
    });
  } catch {
    throw new Error('无法连接本地服务，请确认服务仍在运行后重试。');
  }
  try {
    data = await res.json();
  } catch {
    throw new Error('本地服务返回异常数据，请重试并查看服务终端。');
  }
  if (!res.ok) {
    const error = new Error(data.error || '本地服务响应异常');
    error.conflict = res.status === 409;
    throw error;
  }
  return data;
}

function accept(next) { state = next; }
function blank() { return {letter: null, confidence: '未提供', note: '', marked: false}; }
function response(number) {
  const saved = drafts[number] || blank();
  return {letter: saved.letter, confidence: saved.confidence, note: saved.note, marked: saved.marked};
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
  $('progress').textContent = `已答 ${tally.answered} / ${state.questions.length}`;
  $('counts').textContent = `未答 ${state.questions.length - tally.answered} 题 · 复查 ${tally.marked} 题`;
  $('numbers').replaceChildren();
  for (const question of state.questions) {
    const saved = response(question.number);
    const button = document.createElement('button');
    button.textContent = `${question.number}${saved.marked ? '★' : saved.letter ? '' : '○'}`;
    button.ariaLabel = `第${question.number}题，${saved.letter ? '已答' : '未答'}${saved.marked ? '，标记复查' : ''}`;
    button.className = (saved.letter ? 'answered ' : '') + (question.number === current + 1 ? 'current' : '');
    button.onclick = () => { current = question.number - 1; renderQuestion(); };
    $('numbers').append(button);
  }
}
function renderQuestion() {
  const question = state.questions[current];
  const saved = response(question.number);
  $('position').textContent = `第 ${question.number} 题 / 共 ${state.questions.length} 题`;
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
  if (typeof value !== 'number' || !Number.isFinite(value) || value < 0) return '用时记录不可用';
  const seconds = Math.floor(value);
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor(seconds % 3600 / 60);
  return `${hours ? hours + '小时' : ''}${minutes}分${seconds % 60}秒`;
}
function outcomeText(outcome) {
  return {correct: '正确', incorrect: '错误', unanswered: '未答'}[outcome] || '未答';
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
    title.textContent = `第 ${question.number} 题 · ${outcomeText(question.outcome)}`;
    const detail = document.createElement('p');
    detail.textContent = `${question.stem} 你的答案 ${question.user_letter || '未答'}，正确答案 ${question.correct_letter}。`;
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
      button.setAttribute('aria-label', '复制答卷路径');
      button.title = '复制答卷路径';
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
          $('copy-status').textContent = '答卷路径已复制。';
        } catch {
          $('copy-status').textContent = '复制失败，请手动选择并复制上方路径。';
        }
      };
      row.append(button);
    }
    $('files').append(row);
  }
  message(`已交卷 · 答对 ${score.correct} / ${score.total}`);
}
function render() {
  const ready = state.status === 'ready';
  const done = state.status === 'submitted';
  $('batch').textContent = state.title;
  $('welcome').hidden = !ready;
  $('exam').hidden = ready || done;
  $('done').hidden = !done;
  if (ready) $('intro').textContent = `本卷 ${state.questions.length} 题，每题四个备选答案。点击开始进入第一题，交卷后显示总用时和成绩。`;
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
  message(failed ? '存在未保存修改，请重试保存。' : '正在保存…', failed);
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
    if (state.status === 'in_progress') message('已保存到本地服务');
  } catch (error) {
    failed = true;
    conflict = !!error.conflict;
    message(error.message + '；当前页面待保存的修改仍保留。', true);
  } finally {
    busy = false;
  }
}
async function action(name) {
  if (busy || jobs.length || failed) {
    message('仍有未保存的修改，请先重试保存或处理版本冲突。', true);
    return;
  }
  try {
    const next = await api(name, {attempt_id: state.attempt_id, revision: state.revision});
    accept(next);
    drafts = structuredClone(next.responses);
    render();
    if (name === 'start') message('已开始 · 已保存到本地服务');
  } catch (error) {
    failed = true;
    conflict = !!error.conflict;
    message(error.message, true);
  }
}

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
  message('正在重试…');
  if (jobs.length) await pump();
  else await load();
};
$('reload').onclick = () => {
  if (confirm('重新载入会丢弃本页尚未保存的修改，并使用服务端最新答案。请先记下需要保留的修改。')) location.reload();
};
$('submit').onclick = () => {
  if (busy || jobs.length || failed) {
    message('仍有未保存的修改，请先处理保存状态，再交卷。', true);
    return;
  }
  const unanswered = state.questions.length - counts().answered;
  if (confirm(`确认交卷？${unanswered ? `还有 ${unanswered} 题未答。` : ''}交卷后答案将锁定，并显示本机成绩。`)) action('submit');
};

async function load() {
  try {
    const next = await api('state');
    accept(next);
    drafts = structuredClone(next.responses);
    failed = false;
    conflict = false;
    render();
    if (next.status !== 'submitted') message('已连接 · 服务端记录已恢复');
  } catch (error) {
    failed = true;
    message(error.message || '连接失败，请确认本地服务仍在运行，再重试。', true);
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
      message('版本冲突：其他标签页已更改答案，请重新载入并核对。', true);
    } else accept(next);
  } catch (error) {
    failed = true;
    message(error.message || '连接本地服务失败，请重试。', true);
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
load();
