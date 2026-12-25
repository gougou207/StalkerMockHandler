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

        if VALID_MAC.lower() not in mac.lower():
            self.send_json({"js": False}, 403)
            return

        is_html_path = "/stalker_portal/" in parsed.path

        # 1. Handshake — js كائن
        if action == "handshake":
            self.send_json({"js": {"token": "TEST_TOKEN_123456", "random": "1234567890"}})

        # 2. Profile — js كائن (ProfileResponse.java)
        elif action == "get_profile":
            self.send_json({"js": {
                "id": 1,
                "name": "Google Reviewer",
                "mac": VALID_MAC,
                "status": 1,
                "blocked": "0",
                "default_timezone": "UTC",
                "locale": "en",
                "stb_type": "MAG250",
                "fname": "Google Reviewer",
                "phone": "",
                "end_date": EXPIRE_DATE,
                "tariff_expired_date": EXPIRE_DATE
            }})

        # 3. Account Info — js كائن في المسار العادي، مصفوفة في HTML
        elif action == "get_main_info" or req_type == "account_info":
            account_data = {
                "mac": VALID_MAC,
                "phone": EXPIRE_DATE,
                "end_date": EXPIRE_DATE,
                "tariff_expired_date": EXPIRE_DATE,
                "status": 1,
                "blocked": "0"
            }
            if is_html_path:
                self.send_json({"js": [account_data]})
            else:
                self.send_json({"js": account_data})

        elif action == "get_account_info":
            account_data = {
                "id": 1,
                "mac": VALID_MAC,
                "status": 1,
                "phone": EXPIRE_DATE,
                "end_date": EXPIRE_DATE
            }
            if is_html_path:
                self.send_json({"js": [account_data]})
            else:
                self.send_json({"js": account_data})

        # 4. Localization — js كائن
        elif action == "get_localization":
            self.send_json({"js": {
                "locale": "en", "timezone": "UTC",
                "language": "en", "country": "US"
            }})

        # 5. Modules — js كائن
        elif action == "get_modules":
            self.send_json({"js": {
                "all": ["tv", "video", "radio"],
                "enabled": ["tv", "video"]
            }})

        # 6. Genres — js مصفوفة (GenreModelResponse)
        elif action == "get_genres":
            self.send_json({"js": [
                {"id": "1", "title": "Test", "alias": "test", "censored": 0}
            ]})

        # 7. VOD / Series Categories — js مصفوفة
        elif action == "get_categories":
            self.send_json({"js": []})

        # 8. Channels — js كائن مع data (ChannelResponse)
        elif action in ("get_all_channels", "get_ordered_list"):
            self.send_json({"js": {
                "data": TEST_CHANNELS,
                "total_items": len(TEST_CHANNELS)
            }})

        # 9. Create Link — js كائن (CmdResponse.java)
        elif action in ("create_link", "itv_get_link"):
            cmd = params.get("cmd", [""])[0]
            # استخراج رقم القناة من cmd (مثل "ffmpeg http://localhost/ch/1_")
            channel_num = 0
            if "/ch/" in cmd:
                try:
                    channel_num = int(cmd.split("/ch/")[1].split("_")[0]) - 1
                except:
                    channel_num = 0
            if 0 <= channel_num < len(STREAM_URLS):
                link = STREAM_URLS[channel_num]
            else:
                link = STREAM_URLS[0]
            self.send_json({"js": {
                "cmd": f"ffmpeg {link}",
                "id": str(channel_num + 1)
            }})

        # 10. EPG — js كائن
        elif action == "get_epg_info":
            self.send_json({"js": {"data": {}}})

        # 11. Default — js مصفوفة
        else:
            self.send_json({"js": []})

    def log_message(self, format, *args):
        pass


port = int(os.environ.get("PORT", 8000))
HTTPServer(("0.0.0.0", port), StalkerMockHandler).serve_forever()
