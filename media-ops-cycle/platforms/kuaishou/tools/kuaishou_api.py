#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""快手开放平台服务端适配器。

仅在后端使用；app_secret 与 access_token 只通过环境变量、服务端内存或
受控 Token Store 传递，不写入日志、不返回给浏览器或客户端。
"""

from __future__ import annotations

import json
import os
import time
import urllib.parse
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Optional, Protocol


BASE_URL = "https" + "://open.kuaishou.com"
RATE_LIMIT_ERROR_CODE = 10000306


class KuaishouAPIError(RuntimeError):
    def __init__(self, endpoint: str, code: int):
        safe_endpoint = endpoint if endpoint.startswith("/") else "/dynamic-upload-endpoint"
        super().__init__(f"Kuaishou API {safe_endpoint} failed: {code}")
        self.endpoint = endpoint
        self.code = code


class KuaishouRateLimitError(KuaishouAPIError):
    def __init__(self, endpoint: str):
        super().__init__(endpoint, RATE_LIMIT_ERROR_CODE)


class KuaishouCircuitOpenError(RuntimeError):
    def __init__(self):
        super().__init__("Kuaishou API circuit breaker is open")


@dataclass(frozen=True, repr=False)
class TokenRecord:
    open_id: str
    access_token: str
    refresh_token: str
    expires_at: float
    scopes: tuple[str, ...] = ()

    @property
    def is_expired(self) -> bool:
        if not self.expires_at:
            return False
        return time.time() >= self.expires_at

    def with_new_token(self, response: Mapping[str, Any]) -> "TokenRecord":
        return TokenRecord(
            open_id=self.open_id,
            access_token=str(response["access_token"]),
            refresh_token=str(response["refresh_token"]),
            expires_at=time.time() + int(response.get("expires_in", 0)),
            scopes=tuple(response.get("scopes") or self.scopes),
        )

    def __repr__(self) -> str:
        return (
            f"TokenRecord(open_id={self.open_id!r}, "
            f"expires_at={self.expires_at!r}, scopes={self.scopes!r})"
        )


class TokenStore(Protocol):
    def save(self, token: TokenRecord) -> None:
        ...

    def get(self, open_id: str) -> TokenRecord | None:
        ...


class MemoryTokenStore:
    def __init__(self) -> None:
        self._tokens: dict[str, TokenRecord] = {}

    def save(self, token: TokenRecord) -> None:
        self._tokens = {**self._tokens, token.open_id: token}

    def get(self, open_id: str) -> TokenRecord | None:
        return self._tokens.get(open_id)


@dataclass(frozen=True)
class UserProfile:
    name: str
    avatar: str
    city: str = ""
    fans: int = 0
    follows: int = 0


@dataclass(frozen=True)
class Photo:
    photo_id: str
    caption: str = ""
    cover: str = ""
    play_url: str = ""
    create_time: int = 0
    like_count: int = 0
    comment_count: int = 0
    view_count: int = 0
    pending: bool = False


Transport = Callable[[str, str, Optional[bytes], Mapping[str, str]], bytes]


def default_transport(method: str, url: str, body: bytes | None, headers: Mapping[str, str]) -> bytes:
    import urllib.request

    request = urllib.request.Request(url=url, data=body, method=method)
    for key, value in headers.items():
        request.add_header(key, value)
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


class KuaishouClient:
    def __init__(
        self,
        *,
        app_id: str | None = None,
        app_secret: str | None = None,
        transport: Transport = default_transport,
        token_store: TokenStore | None = None,
        max_rate_limit_retries: int = 3,
        circuit_failure_threshold: int = 3,
        circuit_cooldown_seconds: float = 60.0,
        sleep: Callable[[float], None] = time.sleep,
        fragment_threshold_bytes: int = 10 * 1024 * 1024,
        fragment_size: int = 10 * 1024 * 1024,
    ) -> None:
        self.app_id = app_id or os.environ.get("KUAISHOU_APP_ID", "")
        self.app_secret = app_secret or os.environ.get("KUAISHOU_APP_SECRET", "")
        if not self.app_id or not self.app_secret:
            raise ValueError("KUAISHOU_APP_ID and KUAISHOU_APP_SECRET are required")
        self._transport = transport
        self._token_store = token_store
        self._max_rate_limit_retries = max_rate_limit_retries
        self._circuit_failure_threshold = circuit_failure_threshold
        self._circuit_cooldown_seconds = circuit_cooldown_seconds
        self._sleep = sleep
        if fragment_threshold_bytes <= 0 or fragment_size <= 0:
            raise ValueError("fragment_threshold_bytes and fragment_size must be positive")
        self._fragment_threshold_bytes = fragment_threshold_bytes
        self._fragment_size = fragment_size
        self._circuit_failures = 0
        self._circuit_opened_at = 0.0

    def __repr__(self) -> str:
        return (
            "KuaishouClient("
            f"app_id={self.app_id!r}, "
            f"token_store={type(self._token_store).__name__!r}, "
            f"max_rate_limit_retries={self._max_rate_limit_retries!r}, "
            f"circuit_failure_threshold={self._circuit_failure_threshold!r})"
        )

    def build_authorization_url(
        self,
        *,
        redirect_uri: str,
        scope: str,
        state: str | None = None,
    ) -> str:
        query = {
            "app_id": self.app_id,
            "redirect_uri": redirect_uri,
            "scope": scope,
            "state": state or uuid.uuid4().hex,
        }
        return BASE_URL + "/oauth2/authorize?" + urllib.parse.urlencode(query)

    def exchange_code(self, code: str) -> TokenRecord:
        params = {
            "app_id": self.app_id,
            "app_secret": self.app_secret,
            "code": code,
            "grant_type": "authorization_code",
        }
        response = self._request_json("GET", "/oauth2/access_token", params=params)
        token = TokenRecord(
            open_id=str(response["open_id"]),
            access_token=str(response["access_token"]),
            refresh_token=str(response["refresh_token"]),
            expires_at=time.time() + int(response.get("expires_in", 0)),
            scopes=tuple(response.get("scopes") or ()),
        )
        if self._token_store:
            self._token_store.save(token)
        return token

    def refresh_access_token(self, open_id: str) -> TokenRecord:
        current = self._token_store.get(open_id) if self._token_store else None
        if current is None:
            raise ValueError("No stored Kuaishou token for open_id")
        params = {
            "app_id": self.app_id,
            "app_secret": self.app_secret,
            "refresh_token": current.refresh_token,
            "grant_type": "refresh_token",
        }
        response = self._request_json("GET", "/oauth2/refresh_token", params=params)
        token = current.with_new_token(response)
        if self._token_store:
            self._token_store.save(token)
        return token

    def get_user_info(self, access_token_or_open_id: str) -> UserProfile:
        access_token = self._resolve_access_token(access_token_or_open_id)
        params = {"app_id": self.app_id, "access_token": access_token}
        response = self._request_json("GET", "/openapi/user_info", params=params)
        user = response.get("user_info") or {}
        return UserProfile(
            name=str(user.get("name", "")),
            avatar=str(user.get("head", "")),
            city=str(user.get("city", "")),
            fans=int(user.get("fan", 0)),
            follows=int(user.get("follow", 0)),
        )

    def list_photos(
        self,
        access_token_or_open_id: str,
        *,
        cursor: str = "",
        count: int = 20,
    ) -> list[Photo]:
        access_token = self._resolve_access_token(access_token_or_open_id)
        params = {
            "app_id": self.app_id,
            "access_token": access_token,
            "cursor": cursor,
            "count": str(count),
        }
        response = self._request_json("GET", "/openapi/photo/list", params=params)
        photos = []
        for item in response.get("video_list") or []:
            photos.append(
                Photo(
                    photo_id=str(item.get("photo_id", "")),
                    caption=str(item.get("caption", "")),
                    cover=str(item.get("cover", "")),
                    play_url=str(item.get("play_url", "")),
                    create_time=int(item.get("create_time", 0)),
                    like_count=int(item.get("like_count", 0)),
                    comment_count=int(item.get("comment_count", 0)),
                    view_count=int(item.get("view_count", 0)),
                    pending=bool(item.get("pending", False)),
                )
            )
        return photos

    def publish_video_file(
        self,
        access_token_or_open_id: str,
        video_path: str | Path,
        *,
        caption: str,
        cover: str = "",
        stereo_type: str = "NOT_SPHERICAL_VIDEO",
    ) -> str:
        return self._publish_video_file(
            access_token_or_open_id,
            video_path,
            caption=caption,
            cover=cover,
            stereo_type=stereo_type,
        )

    def _publish_video_file(
        self,
        access_token_or_open_id: str,
        video_path: Path,
        *,
        caption: str,
        cover: str,
        stereo_type: str,
    ) -> str:
        access_token = self._resolve_access_token(access_token_or_open_id)
        if not video_path.is_file():
            raise ValueError("Video file is missing or unreadable")
        params = {"app_id": self.app_id, "access_token": access_token}
        upload = self._request_json(
            "POST", "/openapi/photo/start_upload", params=params
        )
        upload_token = str(upload["upload_token"])
        endpoint = str(upload["endpoint"]).rstrip("/")
        file_size = video_path.stat().st_size
        if file_size <= self._fragment_threshold_bytes:
            upload_body, content_type = self._multipart_body(
                fields={}, file_path=video_path
            )
            self._request_json(
                "POST",
                endpoint + "/api/upload",
                params={"upload_token": upload_token},
                body=upload_body,
                headers={"Content-Type": content_type},
            )
        else:
            file_bytes = video_path.read_bytes()
            for index, offset in enumerate(
                range(0, file_size, self._fragment_size), start=1
            ):
                fragment = file_bytes[offset : offset + self._fragment_size]
                upload_body, content_type = self._multipart_body(
                    fields={}, file_name=video_path.name, file_bytes=fragment
                )
                self._request_json(
                    "POST",
                    endpoint + "/api/upload/fragment",
                    params={
                        "upload_token": upload_token,
                        "fragment_id": str(index),
                    },
                    body=upload_body,
                    headers={"Content-Type": content_type},
                )
            self._request_json(
                "POST",
                endpoint + "/api/upload/complete",
                params={"upload_token": upload_token},
            )
        publish_fields: dict[str, str] = {
            "caption": caption,
            "stero_type": stereo_type,
        }
        if cover:
            publish_fields["cover"] = cover
        publish_body, content_type = self._multipart_body(
            fields=publish_fields, file_path=None
        )
        publish = self._request_json(
            "POST",
            "/openapi/photo/publish",
            params={
                "app_id": self.app_id,
                "access_token": access_token,
                "upload_token": upload_token,
            },
            body=publish_body,
            headers={"Content-Type": content_type},
        )
        return str((publish.get("video_info") or {}).get("photo_id", ""))

    def _resolve_access_token(self, access_token_or_open_id: str) -> str:
        if not self._token_store:
            return access_token_or_open_id
        token = self._token_store.get(access_token_or_open_id)
        if token is None:
            return access_token_or_open_id
        if token.is_expired:
            token = self.refresh_access_token(token.open_id)
        return token.access_token

    def _multipart_body(
        self,
        *,
        fields: Mapping[str, str],
        file_path: Path | None = None,
        file_name: str = "",
        file_bytes: bytes | None = None,
    ) -> tuple[bytes, str]:
        boundary = "----KuaishouBoundary" + uuid.uuid4().hex
        chunks: list[bytes] = []
        for name, value in fields.items():
            chunks.append(
                (
                    f"--{boundary}\r\n"
                    f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
                    f"{value}\r\n"
                ).encode("utf-8")
            )
        if file_path is not None:
            file_name = file_path.name
            file_bytes = file_path.read_bytes()
        if file_bytes is not None:
            safe_name = file_name.replace('"', "") or "upload.bin"
            chunks.append(
                (
                    f"--{boundary}\r\n"
                    f'Content-Disposition: form-data; name="file"; filename="{safe_name}"\r\n'
                    "Content-Type: application/octet-stream\r\n\r\n"
                ).encode("utf-8")
            )
            chunks.append(file_bytes)
            chunks.append(b"\r\n")
        chunks.append(f"--{boundary}--\r\n".encode("utf-8"))
        body = b"".join(chunks)
        return body, f"multipart/form-data; boundary={boundary}"

    def _request_json(
        self,
        method: str,
        endpoint: str,
        *,
        params: Mapping[str, str] | None = None,
        body: Mapping[str, Any] | bytes | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        if self._circuit_failures >= self._circuit_failure_threshold:
            if time.time() - self._circuit_opened_at < self._circuit_cooldown_seconds:
                raise KuaishouCircuitOpenError()
            self._circuit_failures = 0

        query = urllib.parse.urlencode(params or {})
        if endpoint.startswith("https" + "://"):
            url = endpoint + (("?" + query) if query else "")
        else:
            url = BASE_URL + endpoint + (("?" + query) if query else "")
        request_body: bytes | None
        request_headers = dict(headers or {})
        if isinstance(body, Mapping):
            request_body = json.dumps(body, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            request_headers.setdefault("Content-Type", "application/json")
        else:
            request_body = body

        attempts = self._max_rate_limit_retries + 1
        for attempt in range(attempts):
            raw = self._transport(method, url, request_body, request_headers)
            try:
                response = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                self._record_failure()
                raise KuaishouAPIError(endpoint, -1) from exc
            result = response.get("result", 1)
            error_code = int(response.get("error_code", 0) or 0)
            if result == 1:
                self._reset_circuit()
                return response
            if error_code == RATE_LIMIT_ERROR_CODE:
                self._record_failure()
                if attempt + 1 < attempts:
                    self._sleep(0.5 * (2**attempt))
                    continue
                raise KuaishouRateLimitError(endpoint)
            self._record_failure()
            raise KuaishouAPIError(endpoint, error_code)
        raise KuaishouRateLimitError(endpoint)

    def _record_failure(self) -> None:
        if self._circuit_failures < self._circuit_failure_threshold:
            self._circuit_failures += 1
            if self._circuit_failures == self._circuit_failure_threshold:
                self._circuit_opened_at = time.time()

    def _reset_circuit(self) -> None:
        self._circuit_failures = 0
        self._circuit_opened_at = 0.0


def client_from_environment(
    transport: Transport = default_transport,
    token_store: TokenStore | None = None,
) -> KuaishouClient:
    return KuaishouClient(transport=transport, token_store=token_store)


__all__ = [
    "BASE_URL",
    "KuaishouAPIError",
    "KuaishouCircuitOpenError",
    "KuaishouClient",
    "KuaishouRateLimitError",
    "MemoryTokenStore",
    "Photo",
    "TokenRecord",
    "TokenStore",
    "UserProfile",
    "client_from_environment",
]
