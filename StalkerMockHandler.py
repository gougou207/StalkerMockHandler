from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
import json, os

VALID_MAC = "00:1A:79:00:00:01"

TEST_STREAMS = [
    {
        "id": "1",
        "name": "Test Stream 1 - Big Buck Bunny",
        "number": "1",
        "cmd": "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4",
        "logo": ""
    },
    {
        "id": "2",
        "name": "Test Stream 2 - Sintel",
        "number": "2",
        "cmd": "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/Sintel.mp4",
        "logo": ""
    },
    {
        "id": "3",
        "name": "Test Stream 3 - HLS Test",
        "number": "3",
        "cmd": "https://test-streams.mux.dev/x36xhzz/x36xhzz.m3u8",
        "logo": ""
    }
]

class StalkerMockHandler(BaseHTTPRequestHandler):
    def get_mac(self):
        cookie = self.headers.get("Cookie", "")
        for part in cookie.split(";"):
            if "mac=" in part.lower():
                return part.split("=", 1)[1].strip()
        params = parse_qs(urlparse(self.path).query)
        if "mac" in params:
            return params["mac"][0]
        return self.headers.get("X-MAC", "")

    def send_json(self, obj, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(obj).encode())

    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        action = params.get("action", [""])[0]
        req_type = params.get("type", [""])[0]
        mac = self.get_mac()

        if VALID_MAC.lower() not in mac.lower():
            self.send_json({"js": False}, 403)
            return

        # 1. Handshake
        if action == "handshake":
            res = {"js": {"token": "TEST_TOKEN_123456", "random": "1234567890"}}

        # 2. Profile
        elif action == "get_profile":
            res = {"js": {"id": 1, "name": "Google Reviewer", "mac": VALID_MAC, "status": 1, "blocked": "0"}}

        # 3. Account Info — مع phone غير فارغ
        elif action == "get_main_info" or req_type == "account_info":
            res = {"js": {
                "mac": VALID_MAC,
                "phone": "1234567890",
                "end_date": "2030-12-31",
                "tariff_expired_date": "2030-12-31",
                "status": 1,
                "blocked": "0"
            }}

        elif action == "get_account_info":
            res = {"js": {"id": 1, "mac": VALID_MAC, "status": 1, "phone": "1234567890", "end_date": "2030-12-31"}}

        # 4. Localization
        elif action == "get_localization":
            res = {"js": {
                "locale": "en",
                "timezone": "UTC",
                "language": "en",
                "country": "US"
            }}

        # 5. Modules
        elif action == "get_modules":
            res = {"js": {
                "all": ["tv", "video", "radio"],
                "enabled": ["tv", "video"]
            }}

        # 6. Genres
        elif action == "get_genres":
            res = {"js": {"data": [
                {"id": "1", "title": "Test", "alias": "test", "censored": 0}
            ], "total_items": 1}}

        # 7. Channels / Ordered List
        elif action in ("get_all_channels", "get_ordered_list"):
            res = {"js": {"data": TEST_STREAMS, "total_items": len(TEST_STREAMS)}}

        # 8. Create Link
        elif action in ("create_link", "itv_get_link"):
            cmd = params.get("cmd", [""])[0]
            link = cmd if cmd.startswith("http") else TEST_STREAMS[0]["cmd"]
            res = {"js": {"cmd": link, "id": "1", "stream_id": "1"}}

        # 9. EPG
        elif action == "get_epg_info":
            res = {"js": {"data": {}}}

        # 10. Default
        else:
            res = {"js": []}

        self.send_json(res)

    def log_message(self, format, *args):
        pass

port = int(os.environ.get("PORT", 8000))
HTTPServer(("0.0.0.0", port), StalkerMockHandler).serve_forever()
