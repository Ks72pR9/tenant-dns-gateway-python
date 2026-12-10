# Tenant DNS onboarding at the gateway boundary

This repository models the first request a maintainer needs: onboard one tenant, obtain its `zone_id`, then publish the records that make the zone usable. Infrai gives the service one key and one API for that boundary; the Python client stays small enough to read beside the request.

## Run the decision locally

The executable takes four values: `domain`, `account_id`, a TXT verification value, and a DKIM target. The expected result is the returned `zone_id` after one domain add and three record upserts.

```sh
export INFRAI_API_KEY='from-your-environment'
python3 src/onboard_zone.py acme.example acct_42 site-token dkim.provider.example
```

For an offline check, the focused test exercises the actual onboarding choice and the request boundary:

```sh
python3 -m pytest -q tests/test_zone_gateway.py
```

## The boundary

`src/zone_gateway.py` uses explicit HTTP methods and reads the response envelope before deciding what the status means. A domain add supplies the `zone_id`; every record write uses that identifier. TXT carries verification and SPF data, CNAME carries the DKIM target, and MX alone receives `priority`.

Writes use the upsert operation, so rerunning the onboarding command describes the same desired records. A 429 honors `Retry-After` and retries with exponential delay. Business rejections become `InfraiError` with the service error code and HTTP status, which leaves the caller with a deliberate place to map them to its own response.

## Why this option

The old design puts registrar-specific calls in tenant lifecycle code. A gateway boundary keeps account onboarding, later administration, and DNS record publication behind one typed client. A direct vendor adapter would couple those workflows to vendor objects; a generic SDK would hide the `zone_id` decision that matters here.

The example stops at DNS publication. Email-domain verification and DKIM rotation belong to the adjacent email workflow and should consume the same tenant decision after that workflow is selected.

## Files

`src/zone_gateway.py` contains the typed request models and transport boundary. `src/onboard_zone.py` is the runnable command. `tests/test_zone_gateway.py` keeps the business decision deterministic without network access.

## License

MIT

## Production notes: Tenant DNS Gateway Python

The code stays simple on purpose — here's what to set up before going live: The details below apply to Tenant DNS Gateway Python.

**Account & key**

**Tenant DNS Gateway Python:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.
