from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
import json, os

VALID_MAC = "00:1A:79:00:00:01"
EXPIRE_DATE = "2030-12-31"

STREAM_URLS = [
    "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4",
    "https://commondatastorage.googleapis.com/gtv-videos-bucket/sample/Sintel.mp4",
    "https://test-streams.mux.dev/x36xhzz/x36xhzz.m3u8",
]

CHANNEL_NAMES = [
    "Test Stream 1 - Big Buck Bunny",
    "Test Stream 2 - Sintel",
    "Test Stream 3 - HLS Test",
]

def make_channel(idx, name, url):
    ch_id = str(idx + 1)
    cmd = f"ffmpeg {url}"
    return {
        "id": ch_id, "name": name, "number": ch_id, "censored": 0,
        "cmd": cmd, "cost": "0", "count": "0", "status": 1, "hd": 0,
        "tv_genre_id": "1", "base_ch": "1", "xmltv_id": "", "service_id": "",
        "bonus_ch": "0", "volume_correction": "0", "mc_cmd": "",
        "enable_tv_archive": 0, "wowza_tmp_link": "0", "wowza_dvr": "0",
        "use_http_tmp_link": "1", "monitoring_status": "1",
        "enable_monitoring": "0", "enable_wowza_load_balancing": "0",
        "cmd_1": "", "cmd_2": "", "cmd_3": "", "logo": "", "correct_time": "0",
        "nimble_dvr": "0", "allow_pvr": 0, "allow_local_pvr": 0,
        "allow_remote_pvr": 0, "modified": "", "allow_local_timeshift": "1",
        "nginx_secure_link": "1", "tv_archive_duration": 0, "locked": 0,
        "lock": 0, "fav": 0, "archive": 0, "genres_str": "",
        "cur_playing": "[No channel info]", "epg": [], "open": 1,
        "cmds": [{
            "id": ch_id, "ch_id": ch_id, "priority": "0", "url": cmd,
            "status": "1", "use_http_tmp_link": "1", "wowza_tmp_link": "0",
            "user_agent_filter": "", "use_load_balancing": "0", "changed": "",
            "enable_monitoring": "0", "enable_balancer_monitoring": "0",
            "nginx_secure_link": "1", "flussonic_tmp_link": "0"
        }],
        "use_load_balancing": 0, "pvr": 0
    }

TEST_CHANNELS = [make_channel(i, CHANNEL_NAMES[i], STREAM_URLS[i]) for i in range(3)]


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

        # ✅ اكتشاف المسار: HTML أم عادي؟
        is_html_path = "/stalker_portal/" in parsed.path

        if VALID_MAC.lower() not in mac.lower():
            self.send_json({"js": False}, 403)
            return

        # ✅ دالة مساعدة: ترسل الشكل الصحيح حسب المسار
        def respond(data, total_items=None):
            if is_html_path:
                # HTML path: js مصفوفة
                if isinstance(data, list):
                    self.send_json({"js": data})
                else:
                    self.send_json({"js": [data]})
            else:
                # Regular path: js كائن مع data
                if isinstance(data, list):
                    self.send_json({"js": {"data": data, "total_items": total_items or len(data)}})
                else:
                    self.send_json({"js": data})

        # 1. Handshake
        if action == "handshake":
            respond({"token": "TEST_TOKEN_123456", "random": "1234567890"})

        # 2. Profile
        elif action == "get_profile":
            respond({"id": 1, "name": "Google Reviewer", "mac": VALID_MAC, "status": 1, "blocked": "0"})

        # 3. Account Info
        elif action == "get_main_info" or req_type == "account_info":
            respond({
                "mac": VALID_MAC, "phone": EXPIRE_DATE,
                "end_date": EXPIRE_DATE, "tariff_expired_date": EXPIRE_DATE,
                "status": 1, "blocked": "0"
            })

        elif action == "get_account_info":
            respond({"id": 1, "mac": VALID_MAC, "status": 1, "phone": EXPIRE_DATE, "end_date": EXPIRE_DATE})

        # 4. Localization
        elif action == "get_localization":
            respond({"locale": "en", "timezone": "UTC", "language": "en", "country": "US"})

        # 5. Modules
        elif action == "get_modules":
            respond({"all": ["tv", "video", "radio"], "enabled": ["tv", "video"]})

        # 6. Genres (Live)
        elif action == "get_genres":
            genres = [{"id": "1", "title": "Test", "alias": "test", "censored": 0}]
            respond(genres, len(genres))

        # 7. VOD Categories
        elif action == "get_categories" and req_type == "vod":
            respond([], 0)

        # 8. Series Categories
        elif action == "get_categories" and req_type == "series":
            respond([], 0)

        # 9. Channels
        elif action in ("get_all_channels", "get_ordered_list"):
            respond(TEST_CHANNELS, len(TEST_CHANNELS))

        # 10. Create Link
        elif action in ("create_link", "itv_get_link"):
            cmd = params.get("cmd", [""])[0]
            link = cmd if cmd.startswith("http") else STREAM_URLS[0]
            respond({"cmd": f"ffmpeg {link}", "id": "1", "stream_id": "1"})

        # 11. EPG
        elif action == "get_epg_info":
            respond({})

        # 12. Default
        else:
            respond([] if is_html_path else {})

    def log_message(self, format, *args):
        pass

port = int(os.environ.get("PORT", 8000))
HTTPServer(("0.0.0.0", port), StalkerMockHandler).serve_forever()
