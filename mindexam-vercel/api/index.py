import os
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
from server import Handler, initialize

ready = False


class handler(Handler):
    def dispatch(self, operation):
        global ready
        if not os.environ.get('DATABASE_URL') or not os.environ.get('MINDEXAM_PASSWORD'):
            self.send_error(503, 'Missing deployment configuration')
            return
        if not ready:
            initialize()
            ready = True
        route = parse_qs(urlsplit(self.path).query).get('endpoint', [None])[0]
        if route:
            self.path = '/api/' + route
        operation(self)

    def do_GET(self):
        self.dispatch(Handler.do_GET)

    def do_POST(self):
        self.dispatch(Handler.do_POST)
