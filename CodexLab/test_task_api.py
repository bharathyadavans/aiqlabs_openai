import concurrent.futures
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import uvicorn

from app import store
from app.main import app


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.original_file = store.DATA_FILE
        store.DATA_FILE = Path(cls.temp.name) / 'tasks.json'
        # Bind an ephemeral port to avoid colliding with a running lab server.
        import socket
        cls.sock = socket.socket()
        cls.sock.bind(('127.0.0.1', 0))
        cls.sock.listen(128)
        cls.base = 'http://127.0.0.1:' + str(cls.sock.getsockname()[1])
        cls.server = uvicorn.Server(uvicorn.Config(app, log_level='error'))
        cls.thread = threading.Thread(target=cls.server.run, kwargs={'sockets': [cls.sock]}, daemon=True)
        cls.thread.start()
        for _ in range(200):
            if cls.server.started:
                return
            time.sleep(.05)
        raise RuntimeError('Test server failed to start')

    @classmethod
    def tearDownClass(cls):
        cls.server.should_exit = True
        cls.thread.join(10)
        cls.sock.close()
        store.DATA_FILE = cls.original_file
        cls.temp.cleanup()

    def setUp(self):
        store.DATA_FILE.unlink(missing_ok=True)

    def request(self, path, payload=None):
        data = None if payload is None else json.dumps(payload).encode()
        req = Request(self.base + path, data=data, headers={'Content-Type': 'application/json'})
        try:
            with urlopen(req, timeout=10) as res:
                return res.status, json.load(res)
        except HTTPError as exc:
            with exc:
                return exc.code, json.load(exc)

    def create(self, title, description='', priority='medium'):
        status, result = self.request('/tasks', dict(title=title, description=description, priority=priority))
        self.assertEqual(status, 201)
        return result

    def test_crud_filter_search_and_completion(self):
        self.assertEqual(self.request('/health'), (200, {'status':'ok'}))
        self.assertEqual(self.request('/tasks'), (200, []))
        one = self.create('Alpha launch', 'Release PLAN', 'high')
        two = self.create('Beta report', 'alpha archive', 'low')
        three = self.create('Gamma plan')
        status, completed = self.request(f"/tasks/{two['id']}/complete", {})
        self.assertEqual(status, 200)
        self.assertEqual(completed['status'], 'done')
        self.assertIsNotNone(completed['completed_at'])
        self.assertEqual(self.request(f"/tasks/{two['id']}")[1], completed)
        self.assertEqual(json.loads(store.DATA_FILE.read_text())[1]['status'], 'done')
        cases = [({'status':'open'}, [one['id'], three['id']]),
                 ({'status':'done'}, [two['id']]),
                 ({'q':'ALPHA'}, [one['id'], two['id']]),
                 ({'q':'ARCHIVE'}, [two['id']]),
                 ({'q':'lan'}, [one['id'], three['id']]),
                 ({'q':'missing'}, []),
                 ({'status':'open','q':'alpha'}, [one['id']]),
                 ({'status':'done','q':'ALPHA'}, [two['id']]),
                 ({'status':'done','q':'plan'}, [])]
        for params, expected in cases:
            with self.subTest(params=params):
                status, result = self.request('/tasks?' + urlencode(params))
                self.assertEqual(status, 200)
                self.assertEqual([t['id'] for t in result], expected)

    def test_validation_and_boundaries(self):
        for payload in [{'title':'ab'}, {'title':'x'*81}, {}, {'title':None},
                        {'title':'valid','description':'x'*201},
                        {'title':'valid','priority':'urgent'}]:
            with self.subTest(payload=payload):
                self.assertEqual(self.request('/tasks', payload)[0], 422)
        for path, expected in [('/tasks?status=invalid',422),('/tasks?q=',422),
                               ('/tasks/abc',422),('/tasks/999',404)]:
            with self.subTest(path=path): self.assertEqual(self.request(path)[0], expected)
        self.assertEqual(self.request('/tasks/999/complete', {})[0], 404)
        self.assertEqual(self.request('/tasks'), (200, []))
        status, task = self.request('/tasks', {'title':'abc'})
        self.assertEqual(status, 201)
        self.assertEqual((task['id'],task['description'],task['priority'],task['status'],task['completed_at']), (1,'','medium','open',None))
        self.assertEqual(self.request('/tasks', {'title':'x'*80,'description':'y'*200,'priority':'high'})[0], 201)

    def test_simultaneous_creates_preserve_all_tasks(self):
        def create(i):
            return self.request('/tasks', {'title':f'Task {i}'})
        with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
            results = list(pool.map(create, range(40)))
        self.assertTrue(all(code == 201 for code, _ in results))
        ids = [task['id'] for _, task in results]
        self.assertEqual(len(set(ids)), 40)
        self.assertEqual(len(self.request('/tasks')[1]), 40)

if __name__ == '__main__':
    unittest.main()
