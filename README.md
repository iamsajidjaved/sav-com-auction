# Sav.com Auction Domain Scanner

Scans the [Sav.com](https://sav.com) marketplace auction API for expired domains and filters them by TLD, age (via the Wayback Machine), and registration availability (via WHOIS). Qualified domains are saved to `domains.txt`.

## Prerequisites

- Python 3.8 or higher — [download here](https://www.python.org/downloads/)
- Git (optional) — to clone the repo

## Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/your-username/sav-com-auction.git
cd sav-com-auction
```

Or download and extract the ZIP.

### 2. Create a virtual environment

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install requests python-whois
```

### 4. Get your session ID

1. Open https://v2.sav.com/domains/auctions in your browser
2. Press **F12** (or right-click → **Inspect**) to open DevTools
3. Go to the **Application** tab
4. In the left sidebar, expand **Cookies** → click **https://v2.sav.com**
5. Find the cookie named **`logged_out_user_session_id`**
6. Copy its value

### 5. Configure

Open `config.ini` and paste your session ID:

```ini
[api]
base_url = https://marketplace.api.virtualcloudmanager.com/v1/bidder/list/
username = your_username
user_session_id = PASTE_YOUR_SESSION_ID_HERE

[query_params]
page_num = 1
page_rows = 50000
currency = USD
completion_status = active

[filters]
tlds = za.com,sa.com,ru.com,in.net
min_age_years = 10
```

| Setting | Description |
|---|---|
| `user_session_id` | Session cookie from Sav.com (see step 4) |
| `page_rows` | Number of domains fetched per API page (max 50000) |
| `currency` | Currency for bid prices (`USD`, `EUR`, etc.) |
| `completion_status` | Auction status filter (`active`, `completed`, etc.) |
| `tlds` | Comma-separated list of TLDs to match (e.g. `za.com,sa.com,ru.com,in.net`) |
| `min_age_years` | Minimum domain age in years based on Wayback Machine data. Set to `0` to skip age filtering |

### 6. Run

```bash
python sav_auction.py
```

## How It Works

The script applies three filters in order. A domain must pass **all three** to be saved:

1. **TLD filter** — keeps only domains ending in one of the configured TLDs
2. **Domain age check** — queries the [Wayback Machine](https://web.archive.org) for the earliest archived snapshot and calculates the domain's age. Domains below `min_age_years` are skipped
3. **Availability check** — performs a WHOIS lookup. Only domains that are **not currently registered** are included

Results are saved to `domains.txt` (one domain per line).

## Output Example

```
Fetching page 1...
  Total: 455000 listings across 10 pages
  TLD matches: 3 on page 1
    + example.za.com (12.4 years, available)
    - sample.sa.com (8.2 years, registered, skipped)
    - test.ru.com (no archive data, skipped)
Fetching page 2/10...
  TLD matches: 0 on page 2
...

Done. 1 domains saved to domains.txt
```

## Troubleshooting

| Issue | Solution |
|---|---|
| `ModuleNotFoundError: No module named 'requests'` | Activate the venv and run `pip install requests python-whois` |
| `401 Unauthorized` | Your session ID is expired or invalid. Get a new one from the browser cookie |
| No TLD matches found | The configured TLDs may be rare. Try adding more common ones like `com,net,org` |
| Script is slow | Each matching domain requires a Wayback Machine + WHOIS lookup. This is rate-limited to avoid bans |
