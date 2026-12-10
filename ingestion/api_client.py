"""Fetch fleet records and the dataset update timestamp from Seattle Open Data."""

import requests
import json
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from datetime import datetime, timezone

 
# -------------------------------
# Initial setup with retry handling
# -------------------------------

# 1. URL and paramaters for api request
url = "https://data.seattle.gov/resource/enxu-fgzb.json"
params = {"$limit": 10000}

# 2. Metadata URL and paramaters for api request
metadata_url = "https://data.seattle.gov/api/views/enxu-fgzb.json"


def create_api_session():
    # Retry Object
    retry_policy = Retry(
        total=2,
        connect=2,
        read=2,
        status=2,
        other=0,
        allowed_methods={"GET"},
        status_forcelist=[429, 500, 502, 503, 504],
        backoff_factor=1,
        respect_retry_after_header=True,
        raise_on_status=False,
    )

    # Adapter
    adapter = HTTPAdapter(max_retries=retry_policy)

    session = requests.Session()
    session.mount("https://", adapter)
    return session



def get_fleet_information():
    try:
        with create_api_session() as session:
            response = session.get(url, params=params, timeout=(5,30))
            response.raise_for_status()
            rows = response.json()
    
    except requests.exceptions.Timeout:
        print("API request timed out after retry handling")
        raise

    except requests.exceptions.ConnectionError as error:
        print(f"Could not connect to the API: {error}")
        raise

    except requests.exceptions.HTTPError as error:
        print(f"API returned HTTP {error.response.status_code}")
        raise

    except requests.exceptions.JSONDecodeError as error:
        print(f"API returned invalid JSON: {error}")
        raise

    except requests.exceptions.RequestException as error:
        print(f"Request failed: {error}")
        raise
    return rows

def get_metadata():
    with create_api_session() as session:
        response = session.get(metadata_url, timeout=(5, 30))
        response.raise_for_status()
        metadata = response.json()

    source_updated_at = datetime.fromtimestamp(
    metadata["rowsUpdatedAt"],
    tz=timezone.utc,
    )
    snapshot_date = source_updated_at.date()
    return source_updated_at, snapshot_date

    
   
def sample_output():
    rows = get_fleet_information()
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    sample_output()