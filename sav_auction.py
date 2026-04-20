import configparser
import requests
import sys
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
    page_rows = int(config.get("query_params", "page_rows"))
    output_file = Path(__file__).parent / "domains.txt"

    all_filtered = []
    page_num = 1
    total_pages = None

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

        filtered = filter_by_tld(listings, tlds)
        all_filtered.extend(filtered)
        print(f"  Found {len(filtered)} matching domains on page {page_num}")

        if len(listings) < page_rows or page_num >= total_pages:
            break

        page_num += 1

    with open(output_file, "w") as f:
        for domain in all_filtered:
            f.write(domain + "\n")

    print(f"\nDone. {len(all_filtered)} domains saved to {output_file}")


if __name__ == "__main__":
    main()
