"""本机考试。Python 3.9+，仅标准库，默认只监听本机。"""
import argparse
import copy
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import threading
import time
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

try:
    import fcntl
except ImportError:  # Windows 没有 fcntl，改用标准库 msvcrt。
    fcntl = None

DIRECTORY_BUSY = '该数据目录已有服务运行，请使用原服务或另选目录 / A server is already using this record folder. Use that server, or choose another folder'

STATIC = Path(__file__).resolve().parent / 'static'
MAX_BODY = 16384
LETTERS = 'ABCD'
OPTION_IDS = ('O1', 'O2', 'O3', 'O4')
CONFIDENCE = ('unset', 'sure', 'unsure', 'guess')
LEGACY_CONFIDENCE = {'未提供': 'unset', '确定': 'sure', '犹豫': 'unsure', '猜测': 'guess'}


class Conflict(Exception):
    pass


def stamp(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat()


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def atomic(path, data):
    """同目录替换；写入成功后才替换目标文件。"""
    fd, tmp = tempfile.mkstemp(prefix='.write-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def slug(text):
    value = re.sub(r'[^\w.-]+', '_', text, flags=re.UNICODE).strip('._-')[:48]
    return value or 'exam'


def question_fingerprint(stem, options, answer):
    payload = json.dumps(
        {'stem': stem, 'options': options, 'answer': answer},
        ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(payload.encode()).hexdigest()


def normalize_lang(value):
    return 'en' if str(value or '').lower().startswith('en') else 'zh'


def confidence_code(value):
    if value in CONFIDENCE:
        return value
    return LEGACY_CONFIDENCE.get(value)


def demo_paper(lang='zh'):
    if normalize_lang(lang) == 'en':
        return {
            'title': 'Practice quiz',
            'questions': [
                {'stem': 'What is 2 + 3?', 'options': ['4', '5', '6', '7'], 'answer': 'B'},
                {'stem': 'How many days are in a week?', 'options': ['5', '6', '7', '8'], 'answer': 'C'},
                {'stem': 'Which number is the largest?', 'options': ['2', '9', '3', '1'], 'answer': 'B'},
            ],
        }
    return {
        'title': '原创演示',
        'questions': [
            {'stem': '2＋3等于多少？', 'options': ['4', '5', '6', '7'], 'answer': 'B'},
            {'stem': '一周有几天？', 'options': ['5', '6', '7', '8'], 'answer': 'C'},
            {'stem': '下列哪个数最大？', 'options': ['2', '9', '3', '1'], 'answer': 'B'},
        ],
    }


def both(zh, en):
    return f'{zh} / {en}'


def question_error(index, zh, en):
    return ValueError(both(f'第 {index} 题：{zh}', f'Question {index}: {en}'))


def load_public_paper(raw):
    if isinstance(raw, bytes):
        try:
            raw = raw.decode('utf-8')
        except UnicodeDecodeError as exc:
            raise ValueError(both(
                '题目文件不是 UTF-8。请另存为 UTF-8 后再试',
                'The question file is not UTF-8. Save it as UTF-8 and try again',
            )) from exc
    try:
        paper = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(both(
            f'JSON 格式无效：{exc.msg}，第 {exc.lineno} 行第 {exc.colno} 列',
            f'Invalid JSON: {exc.msg} at line {exc.lineno}, column {exc.colno}',
        )) from exc
    return normalize(paper)


def normalize(paper):
    """把用户 JSON 变成内部题卷。用户只提供 title、stem、options 和 answer。"""
    if not isinstance(paper, dict):
        raise ValueError(both('试卷须为 JSON 对象', 'The question file must be a JSON object'))
    if 'title' not in paper:
        raise ValueError(both('缺少 title 字段', 'Missing title'))
    title = paper.get('title')
    if not isinstance(title, str) or not title.strip() or len(title.strip()) > 120:
        raise ValueError(both('title 须为 1—120 个字符', 'title must be 1–120 characters'))
    if 'questions' not in paper:
        raise ValueError(both('缺少 questions 字段', 'Missing questions'))
    questions = paper.get('questions')
    if not isinstance(questions, list) or not 1 <= len(questions) <= 500:
        raise ValueError(both('题数须为 1—500', 'A question file must contain 1–500 questions'))
    normalized = []
    for index, item in enumerate(questions, 1):
        if not isinstance(item, dict):
            raise question_error(index, '格式无效', 'must be an object')
        if 'stem' not in item:
            raise question_error(index, '缺少 stem 字段。请使用 stem、options、answer，不要写成 question 或 choices',
                                 'missing stem. Use stem, options, and answer, not question or choices')
        stem = item.get('stem')
        if not isinstance(stem, str) or not stem.strip():
            raise question_error(index, '题干为空', 'stem is empty')
        if 'options' not in item:
            raise question_error(index, '缺少 options 字段。它必须是四个选项文本，不要写成 choices',
                                 'missing options. It must be four choice texts, not choices')
        options = item.get('options')
        if (not isinstance(options, list) or len(options) != 4
                or any(not isinstance(value, str) or not value.strip() for value in options)):
            raise question_error(index, '须有正好四个非空选项',
                                 'needs exactly four non-empty choices')
        if 'answer' not in item:
            raise question_error(index, '缺少 answer 字段。请填写 A、B、C 或 D，不要填写选项原文',
                                 'missing answer. Use A, B, C, or D, not the choice text')
        answer = item.get('answer')
        if isinstance(answer, str):
            answer = answer.strip().upper()
        if answer not in LETTERS:
            raise question_error(index, 'answer 须为 A、B、C 或 D，不要填写选项原文',
                                 'answer must be A, B, C, or D, not the choice text')
        option_map = dict(zip(OPTION_IDS, options))
        normalized.append({
            'number': index,
            'question_id': f'Q{index}',
            'stem': stem,
            'options': option_map,
            'display_order': list(OPTION_IDS),
            'standard_answer_id': OPTION_IDS[LETTERS.index(answer)],
            'correct_display_letter': answer,
            'question_sha256': question_fingerprint(stem, options, answer),
        })
    return {'schema_version': 1, 'title': title.strip(), 'questions': normalized}


def render_text(paper):
    lines = [f"共{len(paper['questions'])}题。", '']
    for item in paper['questions']:
        lines += [f"{item['number']}. {item['stem']}", '']
        for letter, option_id in zip(LETTERS, item['display_order']):
            lines.append(f"{letter}. {item['options'][option_id]}")
        lines.append('')
    return '\n'.join(lines).rstrip() + '\n'


def ensure_internal(paper):
    questions = paper.get('questions') if isinstance(paper, dict) else None
    if paper.get('schema_version') != 1 or not isinstance(questions, list) or not questions:
        raise ValueError(both('作答记录无法识别', 'The saved attempt cannot be read'))
    for item in questions:
        if (item.get('correct_display_letter') not in LETTERS
                or set(item.get('options', {})) != set(OPTION_IDS)):
            raise ValueError(both('作答记录无法识别', 'The saved attempt cannot be read'))
    return paper


EXPORT_TEXT = {
    'zh': {
        'title': '# 作答记录',
        'paper': '标题',
        'started': '开始',
        'submitted': '交卷',
        'elapsed': '用时',
        'seconds': '秒',
        'method': '交卷方式',
        'score': '成绩：答对 {correct} / {total}；未答 {unanswered}',
        'files': '完整题面、选项映射、标准答案和备注以同目录 {name} 为准。',
        'header': '| 题号 | 题目ID | 你的答案 | 正确答案 | 结果 | 把握 | 复查 |',
        'blank': '未答',
        'yes': '是',
        'no': '否',
        'outcome': {'correct': '正确', 'incorrect': '错误', 'unanswered': '未答'},
        'confidence': {'unset': '未提供', 'sure': '确定', 'unsure': '犹豫', 'guess': '猜测'},
    },
    'en': {
        'title': '# Answer record',
        'paper': 'Title',
        'started': 'Started',
        'submitted': 'Submitted',
        'elapsed': 'Time',
        'seconds': 'seconds',
        'method': 'Submit reason',
        'score': 'Score: {correct} / {total} correct; unanswered {unanswered}',
        'files': 'The full paper, option mapping, answer key, and notes are in {name} in this folder.',
        'header': '| No. | Question ID | Your answer | Correct answer | Result | Confidence | Review |',
        'blank': 'Unanswered',
        'yes': 'Yes',
        'no': 'No',
        'outcome': {'correct': 'Correct', 'incorrect': 'Incorrect', 'unanswered': 'Unanswered'},
        'confidence': {'unset': 'Not set', 'sure': 'Sure', 'unsure': 'Unsure', 'guess': 'Guess'},
    },
}


def markdown_report(current, rows, score, json_name):
    labels = EXPORT_TEXT[normalize_lang(current.get('locale'))]
    return [
        labels['title'],
        '',
        f"- {labels['paper']}：{current['title']}" if normalize_lang(current.get('locale')) == 'zh'
        else f"- {labels['paper']}: {current['title']}",
        f"- Attempt：{current['attempt_id']}" if normalize_lang(current.get('locale')) == 'zh'
        else f"- Attempt: {current['attempt_id']}",
        f"- 试卷 SHA256：{current['paper_sha256']}" if normalize_lang(current.get('locale')) == 'zh'
        else f"- Paper SHA256: {current['paper_sha256']}",
        f"- {labels['started']}：{current['started_at']}；{labels['submitted']}：{current['submitted_at']}"
        if normalize_lang(current.get('locale')) == 'zh'
        else f"- {labels['started']}: {current['started_at']}; {labels['submitted']}: {current['submitted_at']}",
        f"- {labels['elapsed']}：{current['elapsed_seconds']:.1f}{labels['seconds']}；{labels['method']}：{current['submission_reason']}"
        if normalize_lang(current.get('locale')) == 'zh'
        else f"- {labels['elapsed']}: {current['elapsed_seconds']:.1f} {labels['seconds']}; {labels['method']}: {current['submission_reason']}",
        '- ' + labels['score'].format(**score),
        '- ' + labels['files'].format(name=json_name),
        '',
        labels['header'],
        '| --- | --- | --- | --- | --- | --- | --- |',
    ]


def grade(state):
    rows = []
    correct = incorrect = 0
    unanswered = []
    for question in state['paper']['questions']:
        response = state['responses'].get(str(question['number']), {})
        letter = response.get('letter')
        option_id = (question['display_order'][LETTERS.index(letter)] if letter else None)
        if not letter:
            outcome = 'unanswered'
            unanswered.append(question['number'])
        elif letter == question['correct_display_letter']:
            outcome = 'correct'
            correct += 1
        else:
            outcome = 'incorrect'
            incorrect += 1
        rows.append({
            **question,
            'user_answer_letter': letter,
            'user_answer_id': option_id,
            'confidence': confidence_code(response.get('confidence')) or 'unset',
            'note': response.get('note', ''),
            'marked': response.get('marked', False),
            'last_saved_at': response.get('saved_at'),
            'outcome': outcome,
        })
    score = {
        'correct': correct,
        'incorrect': incorrect,
        'unanswered': len(unanswered),
        'total': len(rows),
    }
    return rows, score, unanswered


def acquire_directory_lock(directory):
    """锁住数据目录，避免两个服务同时写同一份答卷。不引入第三方包。"""
    path = Path(directory) / '.server.lock'
    if os.name == 'nt':
        return _lock_windows(path)
    if fcntl is None:
        raise ValueError(both('当前系统没有可用的文件锁', 'This system has no usable file lock'))
    return _lock_posix(path)


def _lock_posix(path):
    handle = path.open('a')
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        handle.close()
        raise ValueError(DIRECTORY_BUSY)
    return handle


def _lock_windows(path, locking=None, lock_mode=None):
    if locking is None:
        import msvcrt
        locking = msvcrt.locking
        lock_mode = msvcrt.LK_NBLCK
    fd = os.open(path, os.O_RDWR | os.O_CREAT)
    handle = os.fdopen(fd, 'r+b')
    try:
        handle.seek(0, os.SEEK_END)
        if handle.tell() < 1:
            handle.write(b'\0')
            handle.flush()
        handle.seek(0)
        try:
            locking(handle.fileno(), lock_mode, 1)
        except OSError:
            raise ValueError(DIRECTORY_BUSY)
    except Exception:
        handle.close()
        raise
    return handle


class Exam:
    def __init__(self, paper_path, data_dir, new=False, attempt=None, clock=time.time):
        self.clock = clock
        self.lock = threading.RLock()
        self.paper_path = Path(paper_path).resolve()
        raw = self.paper_path.read_bytes()
        fingerprint = hashlib.sha256(raw).hexdigest()
        self.data_dir = Path(data_dir).resolve()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.process_lock = acquire_directory_lock(self.data_dir)
        try:
            index = self.data_dir / ('latest-' + fingerprint + '.json')
            if attempt:
                if not re.fullmatch(r'[0-9a-f]{32}', attempt):
                    raise ValueError(both('attempt ID 无效', 'The attempt ID is not valid'))
                aid = attempt
            elif index.exists() and not new:
                aid = json.loads(index.read_text(encoding='utf-8'))['attempt_id']
                if not re.fullmatch(r'[0-9a-f]{32}', aid):
                    raise ValueError(both('恢复索引无效', 'The resume index is not valid'))
            else:
                aid = uuid.uuid4().hex
            self.folder = self.data_dir / aid
            self.state_path = self.folder / 'state.json'
            if self.state_path.exists():
                self.state = json.loads(self.state_path.read_text(encoding='utf-8'))
                if self.state['paper_sha256'] != fingerprint:
                    raise ValueError(both('题目文件已改变，不能与旧作答关联', 'The question file has changed, so it cannot be joined to the old attempt'))
                ensure_internal(self.state['paper'])
            else:
                if attempt:
                    raise ValueError(both('指定的 attempt 不存在', 'That attempt does not exist'))
                paper = load_public_paper(raw)
                display = render_text(paper)
                self.folder.mkdir()
                now = self.clock()
                self.state = {
                    'schema_version': 1,
                    'attempt_id': aid,
                    'title': paper['title'],
                    'paper_sha256': fingerprint,
                    'display_sha256': hashlib.sha256(display.encode()).hexdigest(),
                    'paper_source': str(self.paper_path),
                    'paper': paper,
                    'status': 'ready',
                    'timing_mode': 'elapsed_on_submit',
                    'started_at': None,
                    'started_epoch': None,
                    'submitted_at': None,
                    'revision': 0,
                    'responses': {},
                    'created_at': stamp(now),
                }
                atomic(self.state_path, encode(self.state))
            atomic(index, encode({'attempt_id': aid}))
        except Exception:
            self.process_lock.close()
            raise

    def commit(self, state):
        atomic(self.state_path, encode(state))
        self.state = state

    def finish(self, reason, lang='zh'):
        current = copy.deepcopy(self.state)
        end = self.clock()
        local_end = datetime.fromtimestamp(end).astimezone()
        locale = normalize_lang(lang)
        stem = f"{local_end:%Y%m%d-%H%M%S}_{slug(current['title'])}_{current['attempt_id'][:8]}"
        suffix = ('_answers.json', '_record.md') if locale == 'en' else ('_答卷.json', '_作答记录.md')
        filenames = {'json': stem + suffix[0], 'markdown': stem + suffix[1]}
        current.update(
            status='submitted',
            locale=locale,
            submitted_at=stamp(end),
            submitted_epoch=end,
            submission_reason=reason,
            export_filenames=filenames,
            elapsed_seconds=max(0, end - current['started_epoch']),
            revision=current['revision'] + 1,
        )
        self.commit(current)
        self.export()

    def export(self):
        """提交事实以 state.json 为准；导出失败可以重试，不覆盖已有且内容不同的文件。"""
        current = self.state
        if current['status'] != 'submitted':
            return
        text = render_text(current['paper'])
        if hashlib.sha256(text.encode()).hexdigest() != current['display_sha256']:
            raise ValueError(both('试卷展示内容与记录不一致', 'The displayed paper does not match the saved record'))
        rows, score, unanswered = grade(current)
        filenames = current['export_filenames']
        report = {key: value for key, value in current.items() if key not in ('paper', 'responses')}
        report.update(
            question_results=rows,
            score=score,
            unanswered=unanswered,
            display_text=text,
            answers={
                str(row['number']): {'letter': row['user_answer_letter'], 'confidence': row['confidence']}
                for row in rows
            },
        )
        lines = markdown_report(current, rows, score, filenames['json'])

        def safe(value):
            return str(value).replace('|', '\\|').replace('\n', ' ').replace('\r', ' ')

        locale = normalize_lang(current.get('locale'))
        labels = EXPORT_TEXT[locale]
        for row in rows:
            yours = row['user_answer_letter'] or labels['blank']
            yours_id = row['user_answer_id'] or '—'
            lines.append('| ' + ' | '.join(safe(value) for value in (
                row['number'], row['question_id'], f"{yours}/{yours_id}",
                f"{row['correct_display_letter']}/{row['standard_answer_id']}",
                labels['outcome'][row['outcome']], labels['confidence'][row['confidence']],
                labels['yes'] if row['marked'] else labels['no'])) + ' |')
        for name, data in (
            (filenames['json'], encode(report)),
            (filenames['markdown'], ('\n'.join(lines) + '\n').encode()),
        ):
            dest = self.folder / name
            if dest.exists():
                if dest.read_bytes() != data:
                    raise OSError('已有提交产物内容不一致，停止覆盖：' + str(dest))
            else:
                atomic(dest, data)

    def public_questions(self, reveal):
        rows, score, _unanswered = grade(self.state)
        questions = []
        for row in rows:
            item = {
                'number': row['number'],
                'stem': row['stem'],
                'options': [
                    {'letter': letter, 'text': row['options'][option_id]}
                    for letter, option_id in zip(LETTERS, row['display_order'])
                ],
            }
            if reveal:
                item.update(
                    user_letter=row['user_answer_letter'],
                    correct_letter=row['correct_display_letter'],
                    outcome=row['outcome'],
                )
            questions.append(item)
        return questions, score

    def view(self):
        with self.lock:
            self.export()
            current = self.state
            reveal = current['status'] == 'submitted'
            questions, score = self.public_questions(reveal)
            payload = {
                'attempt_id': current['attempt_id'],
                'title': current['title'],
                'status': current['status'],
                'revision': current['revision'],
                'started_at': current['started_at'],
                'submitted_at': current['submitted_at'],
                'elapsed_seconds': current.get('elapsed_seconds') if reveal else None,
                'responses': current['responses'],
                'questions': questions,
                'files': [
                    str(self.folder / name)
                    for name in current['export_filenames'].values()
                ] if reveal else [],
            }
            if reveal:
                payload['score'] = score
            return payload

    def change(self, operation, body, lang='zh'):
        with self.lock:
            if body.get('attempt_id') != self.state['attempt_id']:
                raise Conflict('conflict_changed')
            if self.state['status'] == 'submitted':
                if operation != 'submit':
                    raise Conflict('conflict_submitted')
                return self.view()
            if type(body.get('revision')) is not int or body['revision'] != self.state['revision']:
                raise Conflict('conflict_revision')
            current = copy.deepcopy(self.state)
            now = self.clock()
            if operation == 'start':
                if current['status'] != 'ready':
                    raise Conflict('conflict_started')
                current.update(status='in_progress', started_epoch=now, started_at=stamp(now))
            elif operation == 'answer':
                if current['status'] != 'in_progress':
                    raise ValueError('not_started')
                number = body.get('number')
                if type(number) is not int or not 1 <= number <= len(current['paper']['questions']):
                    raise ValueError('bad_number')
                response = body.get('response')
                if not isinstance(response, dict) or set(response) != {'letter', 'confidence', 'note', 'marked'}:
                    raise ValueError('bad_response')
                code = confidence_code(response.get('confidence'))
                if response['letter'] not in [None, *LETTERS] or not code:
                    raise ValueError('bad_answer')
                if (type(response['marked']) is not bool or not isinstance(response['note'], str)
                        or len(response['note']) > 2000):
                    raise ValueError('bad_note')
                current['responses'][str(number)] = {
                    'letter': response['letter'], 'confidence': code,
                    'note': response['note'], 'marked': response['marked'], 'saved_at': stamp(now),
                }
            elif operation == 'submit':
                if current['status'] != 'in_progress':
                    raise ValueError('not_started')
                self.finish('manual', lang)
                return self.view()
            else:
                raise ValueError('unknown_operation')
            current['revision'] += 1
            self.commit(current)
            return self.view()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def reply(self, code, data, mime='application/json; charset=utf-8'):
        if not isinstance(data, bytes):
            data = encode(data)
        self.send_response(code)
        for key, value in {
            'Content-Type': mime,
            'Content-Length': str(len(data)),
            'Cache-Control': 'no-store',
            'X-Content-Type-Options': 'nosniff',
            'Referrer-Policy': 'no-referrer',
            'Content-Security-Policy':
                "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; "
                "frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        }.items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(data)

    def guarded(self, post=False):
        host = self.headers.get('Host')
        port = self.server.server_port
        if host not in (f'127.0.0.1:{port}', f'localhost:{port}'):
            raise PermissionError('bad_host')
        origin = self.headers.get('Origin')
        if origin and origin != 'http://' + host:
            raise PermissionError('bad_origin')
        if self.headers.get('Sec-Fetch-Site') == 'cross-site':
            raise PermissionError('cross_site')
        if post and (self.headers.get('X-Exam-Request') != '1'
                     or self.headers.get('Content-Type') != 'application/json'):
            raise PermissionError('bad_request')

    def dispatch(self, post=False):
        try:
            self.guarded(post)
            if post:
                if self.headers.get('Transfer-Encoding'):
                    raise ValueError('unsupported_body')
                size = int(self.headers.get('Content-Length', '0'))
                if not 0 < size <= MAX_BODY:
                    self.reply(413, {'error': 'body_too_large'})
                    return
                self.connection.settimeout(5)
                body = json.loads(self.rfile.read(size))
                if not isinstance(body, dict):
                    raise ValueError('bad_json')
                operation = {'/api/start': 'start', '/api/answer': 'answer', '/api/submit': 'submit'}.get(self.path)
                if not operation:
                    self.reply(404, {'error': 'not_found'})
                    return
                result = self.current_exam().change(operation, body, self.headers.get('X-Exam-Lang'))
                self.reply(200, result)
                if operation == 'submit' and result['status'] == 'submitted':
                    schedule = getattr(self.server, 'schedule_shutdown', None)
                    if schedule:
                        schedule()
            elif self.path == '/api/state':
                result = self.current_exam().view()
                self.reply(200, result)
                if result['status'] == 'submitted':
                    schedule = getattr(self.server, 'schedule_shutdown', None)
                    if schedule:
                        schedule()
            elif self.path in ('/', '/app.js', '/style.css'):
                name, mime = {
                    '/': ('index.html', 'text/html; charset=utf-8'),
                    '/app.js': ('app.js', 'text/javascript; charset=utf-8'),
                    '/style.css': ('style.css', 'text/css; charset=utf-8'),
                }[self.path]
                self.reply(200, (STATIC / name).read_bytes(), mime)
            else:
                self.reply(404, {'error': 'not_found'})
        except Conflict as exc:
            self.reply(409, {'error': str(exc)})
        except PermissionError as exc:
            self.reply(403, {'error': str(exc)})
        except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
            self.reply(400, {'error': str(exc)})
        except OSError as exc:
            print('保存或导出失败 / Save or export failed:', exc, flush=True)
            self.reply(503, {'error': 'save_failed'})

    def current_exam(self):
        if getattr(self.server, 'exam', None) is not None:
            return self.server.exam
        return self.server.demo_session.open(self.headers.get('X-Exam-Lang'))

    def do_GET(self):
        self.dispatch()

    def do_POST(self):
        self.dispatch(True)


def install_shutdown_timer(server, delay=300):
    """成功导出并返回提交结果后安排一次关闭；多次请求不延长。"""
    lock = threading.Lock()
    scheduled = False

    def schedule():
        nonlocal scheduled
        with lock:
            if scheduled:
                return
            scheduled = True
            timer = threading.Timer(delay, server.shutdown)
            timer.daemon = True
            timer.start()

    server.schedule_shutdown = schedule


def fail(message):
    print('Failed to start / 启动失败: ' + message, file=sys.stderr)
    raise SystemExit(2)


class DemoSession:
    def __init__(self, data_dir, new=False, attempt=None):
        self.data_dir = Path(data_dir)
        self.new = new
        self.attempt = attempt
        self.exam = None
        self._lock = threading.Lock()

    def open(self, lang):
        with self._lock:
            if self.exam is None:
                self.data_dir.mkdir(parents=True, exist_ok=True)
                paper = self.data_dir / 'demo-paper.json'
                if not paper.exists():
                    atomic(paper, encode(demo_paper(lang)))
                self.exam = Exam(paper, self.data_dir, new=self.new, attempt=self.attempt)
                print(
                    f'Attempt / 本轮：{self.exam.state["attempt_id"]}\n'
                    f'Data / 数据：{self.exam.folder}',
                    flush=True,
                )
            return self.exam


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='Local single-answer exam. Each question has four choices. / 本机单选考试。每题四个选项。')
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--paper', type=Path, help='JSON question file, not a PDF or Word file / JSON 题目文件，不是 PDF 或 Word')
    source.add_argument('--demo', action='store_true', help='Built-in practice quiz; no file needed / 使用内置演示卷，无需自备文件')
    parser.add_argument('--data-dir', type=Path, default=Path('records'), help='Record folder, default ./records in the current directory / 作答记录目录，默认当前目录下的 ./records')
    parser.add_argument('--port', type=int, default=8765, help='Default 8765 / 默认 8765')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--new-attempt', action='store_true', help='Start another round and keep the old one / 另开一轮，保留已有记录')
    group.add_argument('--attempt', help='Resume this attempt ID; otherwise resume the latest round for this exact file / 恢复指定 attempt；否则恢复该文件最近一轮')
    args = parser.parse_args(argv)
    exam = None
    try:
        if not args.demo:
            load_public_paper(Path(args.paper).read_bytes())
        try:
            server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
        except OSError as exc:
            if exc.errno == errno.EADDRINUSE:
                raise ValueError(both(
                    f'端口 {args.port} 已被占用。可改用 --port 8766',
                    f'Port {args.port} is already in use. Try --port 8766',
                )) from exc
            raise
        if not args.demo:
            exam = Exam(args.paper, args.data_dir, new=args.new_attempt, attempt=args.attempt)
        server.daemon_threads = True
        if args.demo:
            server.exam = None
            server.demo_session = DemoSession(args.data_dir, args.new_attempt, args.attempt)
        else:
            server.exam = exam
        install_shutdown_timer(server)

        def retry_exports():
            while not stopping.wait(0.5):
                current = server.exam or getattr(server, 'demo_session', None) and server.demo_session.exam
                if current is None:
                    continue
                try:
                    with current.lock:
                        current.export()
                except OSError as exc:
                    print('Save or export failed / 保存或导出失败：', exc, flush=True)

        stopping = threading.Event()
        threading.Thread(target=retry_exports, daemon=True).start()
        print(
            f'Local Exam / 本地考试：http://127.0.0.1:{server.server_port}\n'
            + (f'Attempt / 本轮：{exam.state["attempt_id"]}\nData / 数据：{exam.folder}\n' if exam else '')
            + 'Ctrl+C stops the server. Closing the browser does not submit or stop it.\n'
            'Ctrl+C 关闭。关闭浏览器不会交卷，也不会停止服务。',
            flush=True,
        )
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            stopping.set()
            server.server_close()
            current = server.exam or getattr(server, 'demo_session', None) and server.demo_session.exam
            if current is not None:
                current.process_lock.close()
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        fail(str(exc))


if __name__ == '__main__':
    main()
