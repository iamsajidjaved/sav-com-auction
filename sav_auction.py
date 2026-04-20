import configparser
import requests
import sys
import time
import whois
from datetime import datetime, timezone
from pathlib import Path


def load_config(config_path="config.ini"):
    config = configparser.ConfigParser()
    config_file = Path(__file__).parent / config_path
    if not config_file.exists():
        print(f"Error: Configuration file not found: {config_file}")
        sys.exit(1)
    config.read(config_file)
    return config


def get_auction_listings(config, page_num):
    base_url = config.get("api", "base_url")

    params = dict(config.items("query_params"))
    params["user_session_id"] = config.get("api", "user_session_id")
    params["page_num"] = page_num

    response = requests.get(base_url, params=params, timeout=30)

    if response.status_code == 200:
        return response.json()
    elif response.status_code == 400:
        data = response.json()
        print(f"Bad Request: {data.get('error_message', 'Unknown error')}")
    elif response.status_code == 401:
        print("Unauthorized: API key is invalid or IP is not whitelisted.")
        print("Contact support@sav.com to whitelist your IP address.")
    else:
        print(f"Unexpected error: {response.status_code} - {response.text}")

    return None


def get_domain_age_years(domain):
    """Check the Wayback Machine for the earliest snapshot and return domain age in years."""
    url = f"https://archive.org/wayback/available?url={domain}&timestamp=19900101"
    try:
        response = requests.get(url, timeout=15)
        if response.status_code == 200:
            data = response.json()
            snapshot = data.get("archived_snapshots", {}).get("closest", {})
            timestamp = snapshot.get("timestamp")
            if timestamp:
                earliest = datetime.strptime(timestamp[:8], "%Y%m%d").replace(tzinfo=timezone.utc)
                now = datetime.now(timezone.utc)
                age_years = (now - earliest).days / 365.25
                return age_years
    except requests.RequestException:
        pass
    return None


def is_domain_available(domain):
    """Check if a domain is available for registration using WHOIS."""
    try:
        w = whois.whois(domain)
        if w.domain_name is None:
            return True
        return False
    except whois.exceptions.WhoisDomainNotFoundError:
        return True
    except Exception:
        return False


def filter_by_tld(domains, tlds):
    filtered = []
    for item in domains:
        domain_name = item if isinstance(item, str) else item.get("domain_name", "")
        for tld in tlds:
            if domain_name.endswith("." + tld):
                filtered.append(domain_name)
                break
    return filtered


def main():
    config = load_config()
    tlds = [t.strip() for t in config.get("filters", "tlds").split(",")]
    check_age = config.get("filters", "enable_web_archive_check").lower() == "true"
    min_age_years = int(config.get("filters", "min_age_years")) if check_age else 0
    page_rows = int(config.get("query_params", "page_rows"))
    output_file = Path(__file__).parent / "domains.txt"

    count = 0
    page_num = 1
    total_pages = None

    # Clear file at start of each run
    open(output_file, "w").close()

    while True:
        print(f"Fetching page {page_num}{f'/{total_pages}' if total_pages else ''}...")
        data = get_auction_listings(config, page_num)
        if not data:
            break

        if total_pages is None:
            total_rows = int(data.get("total_rows", 0))
            total_pages = (total_rows + page_rows - 1) // page_rows
            print(f"  Total: {total_rows} listings across {total_pages} pages")

        listings = data.get("items", {}).get("domains", [])

        if not listings:
            break

        tld_matches = filter_by_tld(listings, tlds)
        print(f"  TLD matches: {len(tld_matches)} on page {page_num}")

        for domain in tld_matches:
            age = None
            if check_age:
                age = get_domain_age_years(domain)
                if age is None or age < min_age_years:
                    age_str = f"{age:.1f} years" if age is not None else "no archive data"
                    print(f"    - {domain} ({age_str}, skipped)")
                    time.sleep(0.5)
                    continue

            available = is_domain_available(domain)
            if available:
                with open(output_file, "a") as f:
                    if age is not None:
                        f.write(f"{domain} | {int(age)} years\n")
                    else:
                        f.write(f"{domain}\n")
                    f.flush()
                count += 1
                age_info = f"{age:.1f} years, " if age is not None else ""
                print(f"    + {domain} ({age_info}available) [saved]")
            else:
                age_info = f"{age:.1f} years, " if age is not None else ""
                print(f"    - {domain} ({age_info}registered, skipped)")
            time.sleep(0.5)

        if len(listings) < page_rows or page_num >= total_pages:
            break

        page_num += 1

    print(f"\nDone. {count} domains saved to {output_file}")


if __name__ == "__main__":
    main()
