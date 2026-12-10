import json

from src.zone_gateway import DnsRecord, InfraiError, ZoneGateway, onboarding_records


class FakeResponse:
    def __init__(self, envelope, status=200, retry_after=None):
        self.status = status
        self.headers = {"Retry-After": retry_after} if retry_after else {}
        self._body = json.dumps(envelope).encode()

    def read(self):
        return self._body


def test_onboarding_uses_zone_id_and_dns_types():
    records = onboarding_records("acme.test", "site-token", "dkim.target.test")
    assert [record.record_type for record in records] == ["TXT", "CNAME", "MX"]
    assert records[2].priority == 10
    assert all(record.name == "acme.test" or record.name.startswith("dkim.") for record in records)


def test_write_decodes_envelope_before_http_status_and_retries_429():
    responses = iter([
        FakeResponse({"ok": False, "error": {"code": "BUSY"}}, 429, "1"),
        FakeResponse({"ok": True, "data": {"record_id": "r1"}}, 201),
    ])
    calls = []
    delays = []

    def request(req):
        calls.append((req.method, req.full_url, json.loads(req.data)))
        return next(responses)

    gateway = ZoneGateway("test-key", request=request, sleep=delays.append)
    result = gateway.publish_record("zone-7", DnsRecord("TXT", "acme.test", "v=spf1"))
    assert result["data"]["record_id"] == "r1"
    assert delays == [1.0]
    assert calls[0][0] == "PUT"
    assert calls[0][2]["zone_id"] == "zone-7"


def test_business_rejection_is_an_infrai_error():
    def request(_):
        return FakeResponse({"ok": False, "error": {"code": "INVALID_ARGUMENT"}}, 400)

    gateway = ZoneGateway("test-key", request=request)
    try:
        gateway.publish_record("zone-7", DnsRecord("A", "acme.test", "192.0.2.10"))
    except InfraiError as error:
        assert error.code == "INVALID_ARGUMENT"
        assert error.status == 400
    else:
        raise AssertionError("expected business rejection")
