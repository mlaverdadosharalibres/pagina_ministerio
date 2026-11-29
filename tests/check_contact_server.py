"""Prueba HTTP del endpoint real con mail() deshabilitado y reemplazado por un mock."""
import argparse
import http.client
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]


def check(php):
    disabled = subprocess.run([php, str(ROOT / 'dist/api/contact.php')], env=dict(os.environ, REQUEST_METHOD='GET', CONTACT_ENABLED='0'), capture_output=True, text=True, check=True)
    assert json.loads(disabled.stdout)['available'] is False
    with tempfile.TemporaryDirectory() as folder:
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        env = dict(os.environ, CONTACT_ENABLED='1', CONTACT_TO='ministerio@example.test', CONTACT_FROM='sitio@example.test', CONTACT_RATE_DIR=folder, CONTACT_RATE_SECRET='test-only-secret-32-characters-long', CONTACT_ORIGIN='https://example.test')
        process = subprocess.Popen([php, '-d', 'disable_functions=mail', '-d', f'auto_prepend_file={ROOT / "tests/contact_mock.php"}', '-S', f'127.0.0.1:{port}', '-t', str(ROOT / 'dist')], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        cookie = ''
        def request(method='GET', data=None, **extra):
            connection = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
            headers = {'Origin': 'https://example.test', 'Cookie': cookie, 'Content-Type': 'application/json', **extra}
            connection.request(method, '/api/contact.php', json.dumps(data) if data is not None else None, headers)
            response = connection.getresponse()
            result = response.status, json.loads(response.read()), response.getheader('Set-Cookie')
            connection.close()
            return result
        def reset_limit():
            (Path(folder) / 'contact-rate.json').unlink(missing_ok=True)
        try:
            for _ in range(50):
                try:
                    status, result, set_cookie = request()
                    break
                except ConnectionError:
                    time.sleep(.1)
            else:
                raise AssertionError('El servidor local no inició.')
            assert status == 200 and result['available'] is True
            cookie = set_cookie.split(';')[0]
            assert 'HttpOnly' in set_cookie and 'SameSite=Strict' in set_cookie
            valid = dict(token=result['token'], name='Prueba', email='prueba@example.test', phone='', comments='', reasons=[6], articles=[], preference=2, consent=True, website='')
            assert request('POST', {**valid, 'token': 'incorrecto'})[0] == 403
            assert request('POST', valid, Origin='https://otro.example.test')[0] == 403
            assert request('POST', {**valid, 'website': 'bot'})[0] == 422
            assert request('POST', {**valid, 'email': 'invalido'})[0] == 422
            assert request('POST', valid, **{'X-Test-Transport': 'fail'})[0] == 502
            status, result, _ = request('POST', valid)
            assert status == 200 and result['accepted'] is True
            # El reintento idéntico usa la aceptación anterior, sin invocar el transporte fallido.
            assert request('POST', valid, **{'X-Test-Transport': 'fail'})[1]['accepted'] is True
            assert request('POST', valid)[0] == 429
            reset_limit()
            assert request('POST', {**valid, 'preference': 1})[1]['errors']['phone']
            assert request('POST', {**valid, 'consent': False})[1]['errors']['consent']
            assert request('POST', {**valid, 'comments': 'a' * 41000})[0] == 413
            assert request('PUT', valid)[0] == 405
            print('OK: HTTP real, sesión/CSRF, origen, honeypot, validación, rechazo/aceptación simulados, deduplicación, 429, límites y métodos. Sin correo real.')
        finally:
            process.terminate()
            process.wait(timeout=10)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--php', default='php')
    check(parser.parse_args().php)
