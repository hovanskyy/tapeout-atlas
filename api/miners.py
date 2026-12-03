"""Serverless endpoint for Vercel: every circuit on the boards, its owner, and each block's record history.

Building it reads some 23,000 records and netlists from the chain and takes about half a minute, so the response is
cached at the edge for half an hour and served stale while the next one is built: no visitor waits for it."""
from http.server import BaseHTTPRequestHandler
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            import build_miners
            body = json.dumps(build_miners.build(), separators=(',', ':')).encode()
            status, cache = 200, 'public, s-maxage=1800, stale-while-revalidate=86400'
        except Exception as e:  # the page falls back to the static miners-data.json
            body = json.dumps({'error': '%s: %s' % (type(e).__name__, e)}).encode()
            status, cache = 502, 'no-store'
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', cache)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)
