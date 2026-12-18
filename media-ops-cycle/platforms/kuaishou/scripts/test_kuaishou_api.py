#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""快手开放平台适配器的行为测试。

测试只使用标准库与本地 fake transport，不联网、不落真实凭据。
"""

from __future__ import annotations

import importlib.util
import json
import sys
import unittest
import urllib.parse
from pathlib import Path
from types import SimpleNamespace


TOOL_PATH = Path(__file__).resolve().parents[1] / "tools" / "kuaishou_api.py"
spec = importlib.util.spec_from_file_location("kuaishou_api", TOOL_PATH)
kuaishou_api = importlib.util.module_from_spec(spec)
if spec.loader is None:
    raise RuntimeError("cannot load kuaishou_api")
sys.modules[spec.name] = kuaishou_api
spec.loader.exec_module(kuaishou_api)


class FakeTransport:
    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []
        self.sleeps = []

    def __call__(self, method, url, body=None, headers=None):
        self.requests.append(
            SimpleNamespace(method=method, url=url, body=body, headers=headers or {})
        )
        response = self.responses.pop(0)
        return json.dumps(response).encode("utf-8")

    def sleep(self, seconds):
        self.sleeps.append(seconds)


def token_response(access_token="access-token-1"):
    return {
        "result": 1,
        "access_token": access_token,
        "expires_in": 3600,
        "refresh_token": "refresh-token-1",
        "refresh_token_expires_in": 2592000,
        "open_id": "open-id-1",
        "scopes": ["user_info", "video_info"],
    }


class KuaishouClientTests(unittest.TestCase):
    @staticmethod
    def query_values(request):
        return urllib.parse.parse_qs(urllib.parse.urlsplit(request.url).query)

    def test_authorization_url_keeps_secret_out(self):
        transport = FakeTransport([])
        client = kuaishou_api.KuaishouClient(
            app_id="app-id",
            app_secret="app-secret",
            transport=transport,
            sleep=transport.sleep,
        )
        url = client.build_authorization_url(
            redirect_uri="https" + "://example.test/callback",
            scope="user_info video_info",
            state="state-value",
        )
        self.assertIn("app_id=app-id", url)
        self.assertIn("redirect_uri=", url)
        self.assertIn("state=state-value", url)
        self.assertNotIn("app-secret", url)

    def test_exchange_code_saves_token_and_open_id(self):
        transport = FakeTransport([token_response()])
        store = kuaishou_api.MemoryTokenStore()
        client = kuaishou_api.KuaishouClient(
            app_id="app-id", app_secret="app-secret", transport=transport, token_store=store
        )
        token = client.exchange_code("authorization-code")
        self.assertEqual(token.access_token, "access-token-1")
        self.assertEqual(token.open_id, "open-id-1")
        saved = store.get("open-id-1")
        self.assertEqual(saved.access_token, "access-token-1")
        self.assertTrue(saved.is_expired is not None)
        request = transport.requests[0]
        query = self.query_values(request)
        self.assertEqual(request.method, "GET")
        self.assertIsNone(request.body)
        self.assertEqual(query["app_id"], ["app-id"])
        self.assertEqual(query["app_secret"], ["app-secret"])
        self.assertEqual(query["code"], ["authorization-code"])
        self.assertEqual(query["grant_type"], ["authorization_code"])

    def test_expired_token_is_refreshed_automatically(self):
        transport = FakeTransport(
            [
                token_response("access-token-2"),
                {
                    "result": 1,
                    "user_info": {"name": "示例账号", "head": "avatar"},
                },
            ]
        )
        store = kuaishou_api.MemoryTokenStore()
        store.save(
            kuaishou_api.TokenRecord(
                open_id="open-id-1",
                access_token="expired-token",
                refresh_token="refresh-token-1",
                expires_at=1,
                scopes=("user_info",),
            )
        )
        client = kuaishou_api.KuaishouClient(
            app_id="app-id", app_secret="app-secret", transport=transport, token_store=store
        )
        profile = client.get_user_info("open-id-1")
        self.assertEqual(profile.name, "示例账号")
        self.assertIn("/oauth2/refresh_token", transport.requests[0].url)
        refresh_query = self.query_values(transport.requests[0])
        self.assertIn("access-token-2", transport.requests[1].url)
        self.assertEqual(transport.requests[0].method, "GET")
        self.assertIsNone(transport.requests[0].body)
        self.assertEqual(refresh_query["grant_type"], ["refresh_token"])
        self.assertEqual(refresh_query["refresh_token"], ["refresh-token-1"])
        self.assertEqual(store.get("open-id-1").access_token, "access-token-2")

    def test_user_info_and_photo_list_use_core_openapi_paths(self):
        transport = FakeTransport(
            [
                {"result": 1, "user_info": {"name": "示例账号", "head": "avatar"}},
                {
                    "result": 1,
                    "video_list": [
                        {
                            "photo_id": "photo-1",
                            "caption": "示例作品",
                            "cover": "cover",
                            "play_url": "play",
                            "create_time": 1700000000,
                        }
                    ],
                },
            ]
        )
        client = kuaishou_api.KuaishouClient(
            app_id="app-id", app_secret="app-secret", transport=transport
        )
        profile = client.get_user_info("valid-token")
        photos = client.list_photos("valid-token", cursor="next", count=10)
        self.assertEqual(profile.name, "示例账号")
        self.assertEqual(photos[0].photo_id, "photo-1")
        self.assertIn("/openapi/user_info", transport.requests[0].url)
        self.assertIn("/openapi/photo/list", transport.requests[1].url)
        self.assertIn("cursor=next", transport.requests[1].url)
        self.assertIn("count=10", transport.requests[1].url)

    def test_publish_video_file_returns_photo_id(self):
        upload_endpoint = "https" + "://upload.example.test"
        transport = FakeTransport(
            [
                {"result": 1, "upload_token": "upload-token", "endpoint": upload_endpoint},
                {"result": 1},
                {"result": 1, "video_info": {"photo_id": "photo-1"}},
            ]
        )
        client = kuaishou_api.KuaishouClient(
            app_id="app-id", app_secret="app-secret", transport=transport
        )
        video = Path(__file__).with_name("fixture-video.mp4")
        video.write_bytes(b"fake-video")
        try:
            photo_id = client.publish_video_file(
                "valid-token", video, caption="示例作品", cover="cover-url"
            )
        finally:
            video.unlink()
        self.assertEqual(photo_id, "photo-1")
        self.assertEqual(transport.requests[0].method, "POST")
        self.assertIn("/openapi/photo/start_upload", transport.requests[0].url)
        upload_request = transport.requests[1]
        self.assertEqual(upload_request.method, "POST")
        self.assertIn(upload_endpoint + "/api/upload", upload_request.url)
        self.assertEqual(self.query_values(upload_request)["upload_token"], ["upload-token"])
        self.assertIn(b"fake-video", transport.requests[1].body)
        self.assertTrue(upload_request.headers["Content-Type"].startswith("multipart/form-data; boundary="))
        self.assertIn("/openapi/photo/publish", transport.requests[2].url)
        publish_request = transport.requests[2]
        self.assertEqual(publish_request.method, "POST")
        self.assertEqual(self.query_values(publish_request)["upload_token"], ["upload-token"])
        self.assertIn(
            b'name="caption"\r\n\r\n' + "示例作品".encode("utf-8") + b"\r\n",
            publish_request.body,
        )
        self.assertIn(b'name="cover"\r\n\r\ncover-url\r\n', publish_request.body)
        self.assertIn(b'name="stero_type"\r\n\r\nNOT_SPHERICAL_VIDEO\r\n', publish_request.body)

    def test_large_video_uses_fragment_upload_then_complete(self):
        upload_endpoint = "https" + "://upload.example.test"
        transport = FakeTransport(
            [
                {"result": 1, "upload_token": "upload-token", "endpoint": upload_endpoint},
                {"result": 1},
                {"result": 1},
                {"result": 1},
                {"result": 1},
                {"result": 1, "video_info": {"photo_id": "photo-1"}},
            ]
        )
        client = kuaishou_api.KuaishouClient(
            app_id="app-id",
            app_secret="app-secret",
            transport=transport,
            fragment_threshold_bytes=4,
            fragment_size=4,
        )
        video = Path(__file__).with_name("fixture-large-video.mp4")
        video.write_bytes(b"123456789")
        try:
            photo_id = client.publish_video_file(
                "valid-token", video, caption="示例作品"
            )
        finally:
            video.unlink()
        self.assertEqual(photo_id, "photo-1")
        fragments = transport.requests[1:4]
        expected_bodies = [b"1234", b"5678", b"9"]
        for index, request in enumerate(fragments, start=1):
            self.assertIn(upload_endpoint + "/api/upload/fragment", request.url)
            self.assertEqual(self.query_values(request)["fragment_id"], [str(index)])
            self.assertIn(expected_bodies[index - 1], request.body)
        self.assertIn(upload_endpoint + "/api/upload/complete", transport.requests[4].url)
        self.assertIn("/openapi/photo/publish", transport.requests[5].url)

    def test_rate_limit_uses_backoff_then_circuit_breaker(self):
        rate_limited = {"result": 0, "error_code": 10000306, "error_msg": "rate limited"}
        transport = FakeTransport(
            [rate_limited, rate_limited, rate_limited, rate_limited, rate_limited]
        )
        client = kuaishou_api.KuaishouClient(
            app_id="app-id",
            app_secret="app-secret",
            transport=transport,
            sleep=transport.sleep,
        )
        with self.assertRaises(kuaishou_api.KuaishouRateLimitError):
            client.get_user_info("valid-token")
        self.assertEqual(transport.sleeps, [0.5, 1.0, 2.0])
        with self.assertRaises(kuaishou_api.KuaishouCircuitOpenError):
            client.get_user_info("valid-token")
        self.assertEqual(len(transport.requests), 4)

    def test_errors_do_not_expose_credentials_or_response_body(self):
        transport = FakeTransport(
            [
                {
                    "result": 0,
                    "error_code": 400,
                    "error_msg": "bad request access-token-1",
                    "access_token": "access-token-1",
                }
            ]
        )
        client = kuaishou_api.KuaishouClient(
            app_id="app-id", app_secret="app-secret", transport=transport
        )
        with self.assertRaises(kuaishou_api.KuaishouAPIError) as caught:
            client.get_user_info("access-token-1")
        message = str(caught.exception)
        self.assertNotIn("access-token-1", message)
        self.assertNotIn("app-secret", message)

    def test_repr_does_not_expose_credentials(self):
        transport = FakeTransport([])
        client = kuaishou_api.KuaishouClient(
            app_id="app-id", app_secret="app-secret", transport=transport
        )
        token = kuaishou_api.TokenRecord(
            open_id="open-id-1",
            access_token="access-token-1",
            refresh_token="refresh-token-1",
            expires_at=1,
        )
        self.assertNotIn("app-secret", repr(client))
        self.assertNotIn("access-token-1", repr(token))
        self.assertNotIn("refresh-token-1", repr(token))


if __name__ == "__main__":
    unittest.main()
