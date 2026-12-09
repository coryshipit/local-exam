"""本机四选一测验。Python 3.9+，仅标准库，默认只监听本机。"""
import argparse
import copy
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

DIRECTORY_BUSY = '该数据目录已有服务运行，请使用原服务或另选目录'

STATIC = Path(__file__).resolve().parent / 'static'
MAX_BODY = 16384
LETTERS = 'ABCD'
OPTION_IDS = ('O1', 'O2', 'O3', 'O4')
CONFIDENCE = ('未提供', '确定', '犹豫', '猜测')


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


def demo_paper():
    return {
        'title': '原创演示',
        'questions': [
            {'stem': '2＋3等于多少？', 'options': ['4', '5', '6', '7'], 'answer': 'B'},
            {'stem': '一周有几天？', 'options': ['5', '6', '7', '8'], 'answer': 'C'},
            {'stem': '下列哪个数最大？', 'options': ['2', '9', '3', '1'], 'answer': 'B'},
        ],
    }


def normalize(paper):
    """把用户试卷变成内部题卷。用户只提供标题、题干、四个选项和正确答案。"""
    if not isinstance(paper, dict):
        raise ValueError('试卷须为 JSON 对象')
    title = paper.get('title')
    if not isinstance(title, str) or not title.strip() or len(title.strip()) > 120:
        raise ValueError('标题须为 1—120 个字符')
    questions = paper.get('questions')
    if not isinstance(questions, list) or not 1 <= len(questions) <= 500:
        raise ValueError('题数须为 1—500')
    normalized = []
    for index, item in enumerate(questions, 1):
        if not isinstance(item, dict):
            raise ValueError(f'第 {index} 题格式无效')
        stem = item.get('stem')
        options = item.get('options')
        answer = item.get('answer')
        if isinstance(answer, str):
            answer = answer.strip().upper()
        if not isinstance(stem, str) or not stem.strip():
            raise ValueError(f'第 {index} 题题干为空')
        if (not isinstance(options, list) or len(options) != 4
                or any(not isinstance(value, str) or not value.strip() for value in options)):
            raise ValueError(f'第 {index} 题须有四个非空备选答案')
        if answer not in LETTERS:
            raise ValueError(f'第 {index} 题正确答案须为 A、B、C 或 D')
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
        raise ValueError('作答记录无法识别')
    for item in questions:
        if (item.get('correct_display_letter') not in LETTERS
                or set(item.get('options', {})) != set(OPTION_IDS)):
            raise ValueError('作答记录无法识别')
    return paper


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
            'confidence': response.get('confidence', '未提供'),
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
        raise ValueError('当前系统没有可用的文件锁')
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
                    raise ValueError('attempt ID无效')
                aid = attempt
            elif index.exists() and not new:
                aid = json.loads(index.read_text(encoding='utf-8'))['attempt_id']
                if not re.fullmatch(r'[0-9a-f]{32}', aid):
                    raise ValueError('恢复索引无效')
            else:
                aid = uuid.uuid4().hex
            self.folder = self.data_dir / aid
            self.state_path = self.folder / 'state.json'
            if self.state_path.exists():
                self.state = json.loads(self.state_path.read_text(encoding='utf-8'))
                if self.state['paper_sha256'] != fingerprint:
                    raise ValueError('试卷文件已改变，禁止与旧作答关联')
                ensure_internal(self.state['paper'])
            else:
                if attempt:
                    raise ValueError('指定attempt不存在')
                paper = normalize(json.loads(raw))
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

    def finish(self, reason):
        current = copy.deepcopy(self.state)
        end = self.clock()
        local_end = datetime.fromtimestamp(end).astimezone()
        stem = f"{local_end:%Y%m%d-%H%M%S}_{slug(current['title'])}_{current['attempt_id'][:8]}"
        filenames = {'json': stem + '_答卷.json', 'markdown': stem + '_作答记录.md'}
        current.update(
            status='submitted',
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
            raise ValueError('试卷展示内容与记录不一致')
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
        lines = [
            '# 作答记录',
            '',
            f"- 标题：{current['title']}",
            f"- Attempt：{current['attempt_id']}",
            f"- 试卷 SHA256：{current['paper_sha256']}",
            f"- 开始：{current['started_at']}；交卷：{current['submitted_at']}",
            f"- 用时：{current['elapsed_seconds']:.1f}秒；交卷方式：{current['submission_reason']}",
            f"- 成绩：答对 {score['correct']} / {score['total']}；未答 {score['unanswered']}",
            f"- 完整题面、选项映射、标准答案和备注以同目录 {filenames['json']} 为准。",
            '',
            '| 题号 | 题目ID | 你的答案 | 正确答案 | 结果 | 把握 | 复查 |',
            '| --- | --- | --- | --- | --- | --- | --- |',
        ]

        def safe(value):
            return str(value).replace('|', '\\|').replace('\n', ' ').replace('\r', ' ')

        outcome_text = {'correct': '正确', 'incorrect': '错误', 'unanswered': '未答'}
        for row in rows:
            yours = row['user_answer_letter'] or '未答'
            yours_id = row['user_answer_id'] or '—'
            lines.append('| ' + ' | '.join(safe(value) for value in (
                row['number'], row['question_id'], f"{yours}/{yours_id}",
                f"{row['correct_display_letter']}/{row['standard_answer_id']}",
                outcome_text[row['outcome']], row['confidence'],
                '是' if row['marked'] else '否')) + ' |')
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

    def change(self, operation, body):
        with self.lock:
            if body.get('attempt_id') != self.state['attempt_id']:
                raise Conflict('当前考试已改变，请刷新核对')
            if self.state['status'] == 'submitted':
                if operation != 'submit':
                    raise Conflict('已交卷，禁止修改；请刷新查看提交状态')
                return self.view()
            if type(body.get('revision')) is not int or body['revision'] != self.state['revision']:
                raise Conflict('版本冲突：其他标签页已保存；本次修改未保存，请重新载入后核对')
            current = copy.deepcopy(self.state)
            now = self.clock()
            if operation == 'start':
                if current['status'] != 'ready':
                    raise Conflict('考试已开始，请重新载入')
                current.update(status='in_progress', started_epoch=now, started_at=stamp(now))
            elif operation == 'answer':
                if current['status'] != 'in_progress':
                    raise ValueError('请先开始考试')
                number = body.get('number')
                if type(number) is not int or not 1 <= number <= len(current['paper']['questions']):
                    raise ValueError('题号无效')
                response = body.get('response')
                if not isinstance(response, dict) or set(response) != {'letter', 'confidence', 'note', 'marked'}:
                    raise ValueError('作答字段无效')
                if response['letter'] not in [None, *LETTERS] or response['confidence'] not in CONFIDENCE:
                    raise ValueError('答案或把握程度无效')
                if (type(response['marked']) is not bool or not isinstance(response['note'], str)
                        or len(response['note']) > 2000):
                    raise ValueError('复查标记或备注无效（备注最多2000字）')
                current['responses'][str(number)] = {**response, 'saved_at': stamp(now)}
            elif operation == 'submit':
                if current['status'] != 'in_progress':
                    raise ValueError('尚未开始考试')
                self.finish('manual')
                return self.view()
            else:
                raise ValueError('未知操作')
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
            raise PermissionError('拒绝非本机Host')
        origin = self.headers.get('Origin')
        if origin and origin != 'http://' + host:
            raise PermissionError('拒绝跨来源请求')
        if self.headers.get('Sec-Fetch-Site') == 'cross-site':
            raise PermissionError('拒绝跨站请求')
        if post and (self.headers.get('X-Exam-Request') != '1'
                     or self.headers.get('Content-Type') != 'application/json'):
            raise PermissionError('仅接受本地页面JSON请求')

    def dispatch(self, post=False):
        try:
            self.guarded(post)
            if post:
                if self.headers.get('Transfer-Encoding'):
                    raise ValueError('不支持流式请求体')
                size = int(self.headers.get('Content-Length', '0'))
                if not 0 < size <= MAX_BODY:
                    self.reply(413, {'error': '请求体过大或为空'})
                    return
                self.connection.settimeout(5)
                body = json.loads(self.rfile.read(size))
                if not isinstance(body, dict):
                    raise ValueError('请求须为JSON对象')
                operation = {'/api/start': 'start', '/api/answer': 'answer', '/api/submit': 'submit'}.get(self.path)
                if not operation:
                    self.reply(404, {'error': '路径不存在'})
                    return
                result = self.server.exam.change(operation, body)
                self.reply(200, result)
                if operation == 'submit' and result['status'] == 'submitted':
                    schedule = getattr(self.server, 'schedule_shutdown', None)
                    if schedule:
                        schedule()
            elif self.path == '/api/state':
                result = self.server.exam.view()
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
                self.reply(404, {'error': '路径不存在'})
        except Conflict as exc:
            self.reply(409, {'error': str(exc)})
        except PermissionError as exc:
            self.reply(403, {'error': str(exc)})
        except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
            self.reply(400, {'error': str(exc)})
        except OSError as exc:
            print('请求保存／读取失败：', exc, flush=True)
            self.reply(503, {'error': '磁盘保存或导出失败，尚未确认保存。请保留页面并重试；检查服务终端与磁盘权限。'})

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
    print('启动失败：' + message, file=sys.stderr)
    raise SystemExit(2)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--paper', type=Path, help='简单试卷 JSON：标题、题干、四个备选答案和正确答案')
    source.add_argument('--demo', action='store_true', help='使用内置原创演示卷，无需自备文件')
    parser.add_argument('--data-dir', type=Path, default=Path('records'), help='作答记录目录，默认 ./records')
    parser.add_argument('--port', type=int, default=8765)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--new-attempt', action='store_true', help='明确另开一轮，保留已有记录')
    group.add_argument('--attempt', help='恢复指定 attempt；否则恢复该卷最近一轮')
    args = parser.parse_args(argv)
    try:
        if args.demo:
            args.data_dir.mkdir(parents=True, exist_ok=True)
            args.paper = args.data_dir / 'demo-paper.json'
            if not args.paper.exists():
                atomic(args.paper, encode(demo_paper()))
        exam = Exam(args.paper, args.data_dir, new=args.new_attempt, attempt=args.attempt)
        server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
        server.daemon_threads = True
        server.exam = exam
        install_shutdown_timer(server)

        def retry_exports():
            while not stopping.wait(0.5):
                try:
                    with exam.lock:
                        exam.export()
                except OSError as exc:
                    print('保存／导出失败，将重试：', exc, flush=True)

        stopping = threading.Event()
        threading.Thread(target=retry_exports, daemon=True).start()
        print(
            f'本地测验：http://127.0.0.1:{server.server_port}\n'
            f'Attempt：{exam.state["attempt_id"]}\n'
            f'数据：{exam.folder}\n'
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
            exam.process_lock.close()
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        fail(str(exc))


if __name__ == '__main__':
    main()
