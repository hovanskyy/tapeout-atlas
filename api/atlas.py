"""Serverless endpoint for Vercel: returns a fresh snapshot of the board.

The response is cached at the edge for ten minutes and served stale while a new one is built,
so visitors never wait for the chain and the public RPC nodes see one request per ten minutes."""
from http.server import BaseHTTPRequestHandler
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            import build_data
            body = json.dumps(build_data.build(), ensure_ascii=False, separators=(',', ':')).encode()
            status, cache = 200, 'public, s-maxage=600, stale-while-revalidate=86400'
        except Exception as e:  # the page falls back to the static atlas-data.json
            body = json.dumps({'error': '%s: %s' % (type(e).__name__, e)}).encode()
            status, cache = 502, 'no-store'
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', cache)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)
