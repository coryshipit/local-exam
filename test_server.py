"""原创合成数据。"""
import json
from datetime import datetime
from pathlib import Path
import socket
import tempfile
import threading
import http.client
import unittest
from unittest.mock import patch

import server as web


def public_paper(count=1, answer='A'):
    return {
        'title': '合成测验',
        'questions': [
            {
                'stem': f'第{index}题的题干',
                'options': [f'{index}-A', f'{index}-B', f'{index}-C', f'{index}-D'],
                'answer': answer,
            }
            for index in range(1, count + 1)
        ],
    }


class ExamTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='local-exam-test-')
        self.root = Path(self.tmp.name)
        self.paper = self.root / 'paper.json'
        self.paper.write_bytes(web.encode(web.demo_paper()))
        self.now = 1800000000
        self.exam = web.Exam(self.paper, self.root / 'records', clock=lambda: self.now)

    def tearDown(self):
        self.exam.process_lock.close()
        self.tmp.cleanup()

    def change(self, operation, **kwargs):
        return self.exam.change(operation, {
            'attempt_id': self.exam.state['attempt_id'],
            'revision': self.exam.state['revision'],
            **kwargs,
        })

    def answer(self, letter='B', number=1):
        return self.change('answer', number=number, response={
            'letter': letter, 'confidence': 'unsure', 'note': '测试备注', 'marked': True,
        })

    def test_example_file_matches_demo_and_normalizes(self):
        example = json.loads((Path(__file__).parent / 'examples' / 'paper.json').read_text(encoding='utf-8'))
        self.assertEqual(example, web.demo_paper())
        paper = web.normalize(example)
        self.assertEqual([item['correct_display_letter'] for item in paper['questions']], ['B', 'C', 'B'])
        self.assertEqual(paper['questions'][0]['standard_answer_id'], 'O2')
        english = json.loads((Path(__file__).parent / 'examples' / 'paper.en.json').read_text(encoding='utf-8'))
        self.assertEqual(english, web.demo_paper('en'))
        self.assertIn('What is 2 + 3?', english['questions'][0]['stem'])

    def test_invalid_papers(self):
        for paper in (
            {'title': '缺题'},
            {'title': '空题', 'questions': []},
            {'title': '三选一', 'questions': [{'stem': '题', 'options': ['1', '2', '3'], 'answer': 'A'}]},
            {'title': '五选一', 'questions': [{'stem': '题', 'options': ['1', '2', '3', '4', '5'], 'answer': 'A'}]},
            {'title': '答案无效', 'questions': [{'stem': '题', 'options': ['1', '2', '3', '4'], 'answer': 'E'}]},
            {'title': '空题干', 'questions': [{'stem': '  ', 'options': ['1', '2', '3', '4'], 'answer': 'A'}]},
            {'title': '', 'questions': [{'stem': '题', 'options': ['1', '2', '3', '4'], 'answer': 'A'}]},
        ):
            with self.assertRaises(ValueError):
                web.normalize(paper)
        self.assertEqual(web.normalize({
            'title': '大小写',
            'questions': [{'stem': '题', 'options': ['1', '2', '3', '4'], 'answer': 'b'}],
        })['questions'][0]['correct_display_letter'], 'B')
        with self.assertRaises(ValueError) as caught:
            web.normalize({'title': '错字段', 'questions': [{'question': '题', 'choices': ['1', '2', '3', '4'], 'answer': 'A'}]})
        message = str(caught.exception)
        self.assertIn('missing stem', message)
        self.assertNotIn('stem is empty', message)
        self.assertIn('缺少 stem', message)
        with self.assertRaises(ValueError) as count_error:
            web.normalize({'title': '五选一', 'questions': [{'stem': '题', 'options': ['1', '2', '3', '4', '5'], 'answer': 'A'}]})
        self.assertNotIn('A. prefix', str(count_error.exception))
        self.assertIn('第 1 题：answer', str(web.question_error(1, 'answer 须为 A、B、C 或 D', 'answer must be A, B, C, or D')))
        with self.assertRaises(ValueError) as encoding_error:
            web.load_public_paper(b'\xff\xfe')
        self.assertIn('UTF-8', str(encoding_error.exception))

    def test_busy_port_does_not_create_attempt(self):
        paper = self.root / 'valid.json'
        paper.write_bytes(web.encode(web.demo_paper()))
        data = self.root / 'busy-records'
        held = socket.socket()
        held.bind(('127.0.0.1', 0))
        port = held.getsockname()[1]
        try:
            with self.assertRaises(SystemExit):
                web.main(['--paper', str(paper), '--data-dir', str(data), '--port', str(port)])
        finally:
            held.close()
        self.assertFalse(data.exists())

    def test_restart_save_score_and_immutable_export(self):
        self.change('start')
        self.answer('B')
        aid = self.exam.state['attempt_id']
        self.exam.process_lock.close()
        self.now += 20
        self.exam = web.Exam(self.paper, self.root / 'records', clock=lambda: self.now)
        self.assertEqual(self.exam.state['attempt_id'], aid)
        self.assertEqual(self.exam.view()['responses']['1']['letter'], 'B')
        self.assertNotIn('score', self.exam.view())
        self.assertNotIn('correct_letter', self.exam.view()['questions'][0])
        result = self.change('submit')
        report_path = self.exam.folder / self.exam.state['export_filenames']['json']
        raw = report_path.read_bytes()
        report = json.loads(raw)
        self.assertEqual(report['elapsed_seconds'], 20)
        self.assertEqual(report['unanswered'], [2, 3])
        self.assertEqual(report['score'], {'correct': 1, 'incorrect': 0, 'unanswered': 2, 'total': 3})
        self.assertEqual(report['question_results'][0]['user_answer_id'], 'O2')
        self.assertEqual(report['question_results'][0]['outcome'], 'correct')
        self.assertEqual(report['question_results'][0]['note'], '测试备注')
        local_time = datetime.fromtimestamp(report['submitted_epoch']).astimezone()
        prefix = f"{local_time:%Y%m%d-%H%M%S}_原创演示_{aid[:8]}"
        self.assertEqual(report['export_filenames']['json'], prefix + '_答卷.json')
        markdown = (self.exam.folder / self.exam.state['export_filenames']['markdown']).read_text(encoding='utf-8')
        self.assertIn('答对 1 / 3', markdown)
        self.assertIn('B/O2', markdown)
        self.assertNotIn('未判分', markdown)
        self.assertEqual(result['score']['correct'], 1)
        self.assertEqual(self.change('submit')['revision'], result['revision'])
        self.assertEqual(report_path.read_bytes(), raw)
        with self.assertRaises(web.Conflict):
            self.answer('A')
        self.assertEqual(len(list((self.root / 'records').glob('*/state.json'))), 1)

    def test_english_submit_writes_english_summary_and_codes(self):
        self.change('start')
        self.answer('B')
        self.exam.change('submit', {
            'attempt_id': self.exam.state['attempt_id'],
            'revision': self.exam.state['revision'],
        }, lang='en')
        report = json.loads((self.exam.folder / self.exam.state['export_filenames']['json']).read_text(encoding='utf-8'))
        self.assertEqual(report['locale'], 'en')
        self.assertEqual(report['question_results'][0]['confidence'], 'unsure')
        self.assertTrue(report['export_filenames']['markdown'].endswith('_record.md'))
        markdown = (self.exam.folder / report['export_filenames']['markdown']).read_text(encoding='utf-8')
        self.assertIn('1 / 3 correct', markdown)
        self.assertIn('Unsure', markdown)
        self.assertNotIn('答对', markdown)

    def test_wrong_answer_is_scored_without_autosubmit(self):
        self.change('start')
        self.answer('A')
        self.now += 90061
        self.assertEqual(self.exam.view()['status'], 'in_progress')
        self.assertIsNone(self.exam.view()['elapsed_seconds'])
        self.change('submit')
        report = json.loads((self.exam.folder / self.exam.state['export_filenames']['json']).read_text(encoding='utf-8'))
        self.assertEqual(report['submission_reason'], 'manual')
        self.assertEqual(report['elapsed_seconds'], 90061)
        self.assertEqual(report['question_results'][0]['outcome'], 'incorrect')
        self.assertEqual(report['question_results'][0]['user_answer_id'], 'O1')
        self.assertEqual(report['score']['correct'], 0)

    def test_ready_wait_does_not_count(self):
        self.now += 123
        self.change('start')
        self.now += 37
        self.change('submit')
        self.assertEqual(self.exam.view()['elapsed_seconds'], 37)

    def test_option_letters_map_to_stable_ids(self):
        paper = self.root / 'letters.json'
        paper.write_bytes(web.encode(public_paper(4)))
        self.exam.process_lock.close()
        exam = web.Exam(paper, self.root / 'letters', clock=lambda: self.now)
        try:
            exam.change('start', {'attempt_id': exam.state['attempt_id'], 'revision': 0})
            for index, letter in enumerate('ABCD', 1):
                exam.change('answer', {
                    'attempt_id': exam.state['attempt_id'],
                    'revision': exam.state['revision'],
                    'number': index,
                    'response': {'letter': letter, 'confidence': 'unset', 'note': '', 'marked': False},
                })
            exam.change('submit', {
                'attempt_id': exam.state['attempt_id'],
                'revision': exam.state['revision'],
            })
            rows = json.loads((exam.folder / exam.state['export_filenames']['json']).read_text(encoding='utf-8'))
            self.assertEqual(
                [row['user_answer_id'] for row in rows['question_results']],
                ['O1', 'O2', 'O3', 'O4'],
            )
        finally:
            exam.process_lock.close()

    def test_hundred_questions_and_rejects_too_many(self):
        path = self.root / 'hundred.json'
        path.write_bytes(web.encode(public_paper(100)))
        self.exam.process_lock.close()
        exam = web.Exam(path, self.root / 'hundred', clock=lambda: self.now)
        try:
            self.assertEqual(len(exam.view()['questions']), 100)
            exam.change('start', {'attempt_id': exam.state['attempt_id'], 'revision': 0})
            exam.change('submit', {'attempt_id': exam.state['attempt_id'], 'revision': 1})
            report = json.loads((exam.folder / exam.state['export_filenames']['json']).read_text(encoding='utf-8'))
            self.assertEqual(report['score']['unanswered'], 100)
        finally:
            exam.process_lock.close()
        with self.assertRaises(ValueError):
            web.normalize(public_paper(501))

    def test_failed_write_does_not_claim_save_and_can_retry(self):
        self.change('start')
        before = json.loads(self.exam.state_path.read_text(encoding='utf-8'))
        with patch.object(web, 'atomic', side_effect=OSError('disk full')):
            with self.assertRaises(OSError):
                self.answer()
        self.assertEqual(json.loads(self.exam.state_path.read_text(encoding='utf-8')), before)
        self.answer()
        self.assertEqual(self.exam.state['responses']['1']['letter'], 'B')

    def test_failed_export_repaired_without_unlocking(self):
        self.change('start')
        with patch.object(self.exam, 'export', side_effect=OSError('disk')):
            with self.assertRaises(OSError):
                self.change('submit')
        self.assertEqual(self.exam.state['status'], 'submitted')
        self.assertEqual(self.change('submit')['status'], 'submitted')
        self.assertTrue((self.exam.folder / self.exam.state['export_filenames']['markdown']).exists())
        with self.assertRaises(web.Conflict):
            self.answer()

    def test_old_tab_and_wrong_attempt_rejected(self):
        old = self.exam.view()
        self.change('start')
        with self.assertRaises(web.Conflict):
            self.exam.change('submit', {'attempt_id': old['attempt_id'], 'revision': old['revision']})
        with self.assertRaises(web.Conflict):
            self.exam.change('submit', {'attempt_id': 'wrong', 'revision': self.exam.state['revision']})
        self.answer()
        with self.assertRaises(web.Conflict):
            self.exam.change('answer', {'attempt_id': old['attempt_id'], 'revision': 1, 'number': 1, 'response': {
                'letter': 'A', 'confidence': 'unset', 'note': '', 'marked': False,
            }})

    def test_previous_export_is_never_overwritten(self):
        self.change('start')
        self.change('submit')
        dest = self.exam.folder / self.exam.state['export_filenames']['json']
        dest.write_text('tampered', encoding='utf-8')
        with self.assertRaises(OSError):
            self.exam.view()
        self.assertEqual(dest.read_text(encoding='utf-8'), 'tampered')
        self.assertEqual(self.exam.state['status'], 'submitted')

    def test_windows_lock_uses_stdlib_and_reports_busy(self):
        path = self.root / 'windows.lock'
        calls = []

        def locking(fd, mode, nbytes):
            calls.append((fd, mode, nbytes))
            if len(calls) > 1:
                raise OSError('locked')

        first = web._lock_windows(path, locking=locking, lock_mode=2)
        try:
            self.assertGreaterEqual(path.stat().st_size, 1)
            self.assertEqual(calls[0][1:], (2, 1))
            with self.assertRaises(ValueError) as caught:
                web._lock_windows(path, locking=locking, lock_mode=2)
            self.assertIn('已有服务运行', str(caught.exception))
        finally:
            first.close()

    def test_single_process_and_changed_paper(self):
        with self.assertRaises(ValueError):
            web.Exam(self.paper, self.root / 'records', clock=lambda: self.now)
        self.exam.process_lock.close()
        changed = web.demo_paper()
        changed['title'] = '改过的卷'
        self.paper.write_bytes(web.encode(changed))
        with self.assertRaises(ValueError):
            web.Exam(self.paper, self.root / 'records', attempt=self.exam.state['attempt_id'], clock=lambda: self.now)


class HTTPTests(unittest.TestCase):
    def setUp(self):
        ExamTests.setUp(self)
        self.http = web.ThreadingHTTPServer(('127.0.0.1', 0), web.Handler)
        self.http.exam = self.exam
        self.thread = threading.Thread(target=self.http.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.http.shutdown()
        self.http.server_close()
        self.thread.join()
        ExamTests.tearDown(self)

    def request(self, path='/', method='GET', data=None, headers=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.http.server_port, timeout=5)
        conn.request(method, path, body=data, headers=headers or {})
        response = conn.getresponse()
        body = response.read()
        code = response.status
        conn.close()
        return code, body

    def test_api_hides_answer_keys_until_submit_and_rejects_cross_site(self):
        for path in ('/', '/app.js', '/style.css'):
            code, body = self.request(path)
            self.assertEqual(code, 200, path)
            for secret in (b'standard_answer', b'question_sha256'):
                self.assertNotIn(secret, body, path)
        code, body = self.request('/api/state')
        self.assertEqual(code, 200)
        for secret in (b'correct_letter', b'standard_answer', b'question_sha256', b'"O2"'):
            self.assertNotIn(secret, body)
        for path in ('/../server.py', '/state.json', '/api/paper', '/%2e%2e/server.py'):
            self.assertEqual(self.request(path)[0], 404)
        self.assertEqual(self.request('/api/state', headers={'Origin': 'https://evil.example'})[0], 403)
        self.assertEqual(self.request('/api/state', headers={'Host': 'evil.example'})[0], 403)
        self.assertEqual(self.request('/api/state', headers={'Sec-Fetch-Site': 'cross-site'})[0], 403)

    def test_post_limits_errors_and_save_failure(self):
        headers = {'Content-Type': 'application/json', 'X-Exam-Request': '1'}
        self.assertEqual(self.request('/api/start', 'POST', '{}')[0], 403)
        self.assertEqual(self.request('/api/start', 'POST', 'x' * 17000, headers)[0], 413)
        self.assertEqual(self.request('/api/start', 'POST', '{', headers)[0], 400)
        body = json.dumps({'attempt_id': self.exam.state['attempt_id'], 'revision': 0})
        self.assertEqual(self.request('/api/start', 'POST', body, headers)[0], 200)
        self.assertEqual(self.request('/api/start', 'POST', body, headers)[0], 409)
        answer = json.dumps({
            'attempt_id': self.exam.state['attempt_id'],
            'revision': 1,
            'number': 1,
            'response': {'letter': 'B', 'confidence': 'sure', 'note': '', 'marked': False},
        })
        with patch.object(web, 'atomic', side_effect=OSError('disk')):
            self.assertEqual(self.request('/api/answer', 'POST', answer, headers)[0], 503)
        self.assertEqual(self.request('/api/answer', 'POST', answer, headers)[0], 200)

    def test_successful_submit_schedules_shutdown_but_failed_export_does_not(self):
        web.install_shutdown_timer(self.http, delay=0.1)
        headers = {'Content-Type': 'application/json', 'X-Exam-Request': '1'}
        body = json.dumps({'attempt_id': self.exam.state['attempt_id'], 'revision': 0})
        self.assertEqual(self.request('/api/start', 'POST', body, headers)[0], 200)
        body = json.dumps({'attempt_id': self.exam.state['attempt_id'], 'revision': 1})
        with patch.object(self.exam, 'export', side_effect=OSError('disk')):
            self.assertEqual(self.request('/api/submit', 'POST', body, headers)[0], 503)
        self.assertTrue(self.thread.is_alive())
        code, payload = self.request('/api/submit', 'POST', body, headers)
        self.assertEqual(code, 200)
        result = json.loads(payload)
        self.assertEqual(result['score']['total'], 3)
        self.assertIn('correct_letter', result['questions'][0])
        self.assertTrue(all(Path(path).is_file() for path in result['files']))
        self.thread.join(timeout=3)
        self.assertFalse(self.thread.is_alive())

    def test_unsubmitted_state_does_not_schedule_shutdown(self):
        web.install_shutdown_timer(self.http, delay=0.1)
        self.assertEqual(self.request('/api/state')[0], 200)
        self.thread.join(timeout=0.3)
        self.assertTrue(self.thread.is_alive())


if __name__ == '__main__':
    unittest.main()
