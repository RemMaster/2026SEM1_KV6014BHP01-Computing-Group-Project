"""Shared HTTP client with cookie, CSRF, login, and raw-request support."""
import http.client
import re
from urllib.parse import urlencode

PASSWORD = 'Test-only!Password492'


class Client:
    def __init__(self, port):
        self.port = port
        self.cookie = ''
        self.csrf = ''
        self.last_headers = {}
        self.body = ''

    def request(self, method, path, data=None, extra=None):
        headers = {'Cookie': self.cookie}
        if data is not None:
            headers['Content-Type'] = 'application/x-www-form-urlencoded'
            data = urlencode(data)
        if extra:
            headers.update(extra)
        connection = http.client.HTTPConnection('127.0.0.1', self.port, timeout=20)
        connection.request(method, path, body=data, headers=headers)
        response = connection.getresponse()
        body = response.read().decode('utf8')
        headers = dict(response.getheaders())
        code = response.status
        connection.close()
        self.last_headers = headers
        self.body = body
        if 'Set-Cookie' in headers:
            self.cookie = headers['Set-Cookie'].split(';')[0]
        match = re.search('name="csrf" value="([^"]+)"', body)
        if match:
            self.csrf = match[1]
        return (code, body)

    def get(self, path):
        return self.request('GET', path)

    def post(self, path, data=None, **kwargs):
        payload = {'csrf': self.csrf}
        if data:
            payload.update(data)
        payload.update(kwargs)
        return self.request('POST', path, payload)

    def raw(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection('127.0.0.1', self.port, timeout=20)
        connection.request(method, path, body, {'Cookie': self.cookie, **(headers or {})})
        response = connection.getresponse()
        result = (response.status, response.read())
        connection.close()
        return result

    def login(self, email):
        self.get('/login')
        code, _ = self.post('/login', email=email, password=PASSWORD)
        if code != 303:
            raise AssertionError(('login', email, code, self.body))
        code, _ = self.get('/dashboard')
        if code != 200:
            raise AssertionError(('dashboard', code, self.body))
