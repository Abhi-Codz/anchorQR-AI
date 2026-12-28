from urllib.parse import urlparse
from ipaddress import ip_address


class URLValidationAgent:

    @staticmethod
    def validate(url):

        try:
            parsed = urlparse(url)
            valid = parsed.scheme.lower() in {"http", "https"} and bool(parsed.hostname)
            reason = None

            if not valid:
                reason = "Only complete HTTP or HTTPS URLs are supported."
            elif parsed.username is not None or parsed.password is not None:
                valid = False
                reason = "URLs containing embedded credentials are not fetched."
            else:
                try:
                    address = ip_address(parsed.hostname)
                    if address.is_private or address.is_loopback or address.is_link_local:
                        valid = False
                        reason = "Private, loopback, and link-local IP destinations are not fetched."
                except ValueError:
                    pass

            return {
                "valid": valid,
                "domain": parsed.hostname,
                "reason": reason,
            }

        except Exception:

            return {
                "valid": False,
                "domain": None,
                "reason": "The URL could not be parsed.",
            }

    @staticmethod
    def assess_risk(url):
        """Return local URL risk indicators; this is not a reputation lookup."""
        parsed = urlparse(url)
        findings = []
        score = 0

        if parsed.scheme.lower() == "http":
            findings.append("Unencrypted HTTP connection")
            score += 15

        if parsed.username is not None or parsed.password is not None:
            findings.append("Credentials are embedded in the URL")
            score += 35

        try:
            address = ip_address(parsed.hostname or "")
            findings.append("Destination uses an IP address instead of a domain name")
            score += 30
            if address.is_private or address.is_loopback or address.is_link_local:
                findings.append("Destination address is private, loopback, or link-local")
                score += 25
        except ValueError:
            pass

        return {
            "score": min(score, 100),
            "findings": findings,
        }
