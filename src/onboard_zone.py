from __future__ import annotations

import argparse

from zone_gateway import ZoneGateway, onboarding_records


def onboard(domain: str, account_id: str, verification_value: str, dkim_value: str) -> str:
    gateway = ZoneGateway()
    zone_id = gateway.add_domain(domain, account_id)
    for record in onboarding_records(domain, verification_value, dkim_value):
        gateway.publish_record(zone_id, record)
    return zone_id


def main() -> None:
    parser = argparse.ArgumentParser(description="Onboard one tenant DNS zone")
    parser.add_argument("domain")
    parser.add_argument("account_id")
    parser.add_argument("verification_value")
    parser.add_argument("dkim_value")
    args = parser.parse_args()
    print(onboard(args.domain, args.account_id, args.verification_value, args.dkim_value))


if __name__ == "__main__":
    main()
