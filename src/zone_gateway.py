from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any, Callable, Mapping
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class DnsRecord:
    record_type: str
    name: str
    content: str
    ttl: int = 300
    priority: int | None = None
    proxied: bool = False


class ZoneGateway:
    """Small typed boundary for the DNS decisions made by onboarding."""

    def __init__(
        self,
        api_key: str | None = None,
        request: Callable[..., Any] = urlopen,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.request = request
        self.sleep = sleep

    def _call(self, method: str, path: str, payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
        body: bytes | None = None
        url = f"https://api.infrai.cc{path}"
        if method in {"GET", "DELETE"} and payload:
            url = f"{url}?{urlencode(payload)}"
        elif payload is not None:
            body = json.dumps(payload).encode("utf-8")
        for attempt in range(3):
            request = Request(
                url,
                data=body,
                method=method,
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            )
            response = self.request(request)
            envelope = json.loads(response.read().decode("utf-8"))
            status = getattr(response, "status", 200)
            if not envelope.get("ok"):
                if status == 429 and attempt < 2:
                    retry_after = response.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 2**attempt
                    self.sleep(delay)
                    continue
                error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, status)
            return envelope
        raise InfraiError("REQUEST_REJECTED", {"status": 429}, 429)

    def add_domain(self, domain: str, account_id: str) -> str:
        envelope = self._call("POST", "/v1/dns/domain/add", {"domain": domain, "account_id": account_id})
        return str(envelope["data"]["zone_id"])

    def publish_record(self, zone_id: str, record: DnsRecord) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "zone_id": zone_id,
            "record_type": record.record_type,
            "name": record.name,
            "content": record.content,
            "ttl": record.ttl,
            "proxied": record.proxied,
        }
        if record.priority is not None:
            payload["priority"] = record.priority
        return self._call("PUT", "/v1/dns/record/upsert", payload)


def onboarding_records(domain: str, verification_value: str, dkim_value: str) -> list[DnsRecord]:
    return [
        DnsRecord("TXT", domain, verification_value),
        DnsRecord("CNAME", f"dkim.{domain}", dkim_value),
        DnsRecord("MX", domain, "mail.example.net", priority=10),
    ]
