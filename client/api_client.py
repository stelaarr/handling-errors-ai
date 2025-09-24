# client/api_client.py

import requests
import time

BASE_URL = "http://127.0.0.1:8000"  
MAX_RETRIES = 5
BACKOFF_FACTOR = 0.5  # backoff factor

class APIClient:
    def __init__(self, base_url=BASE_URL):
        self.base_url = base_url

    def _request(self, method, endpoint, **kwargs):
        """Internal request with retry for 5xx errors."""
        url = f"{self.base_url}{endpoint}"
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                resp = requests.request(method, url, **kwargs)
                # If server error, retry
                if resp.status_code >= 500:
                    raise requests.HTTPError(f"Server error {resp.status_code}")
                return resp
            except requests.HTTPError as e:
                if attempt == MAX_RETRIES:
                    raise
                sleep_time = BACKOFF_FACTOR * (2 ** (attempt - 1))
                print(f"Server error, retrying in {sleep_time:.1f}s... (attempt {attempt})")
                time.sleep(sleep_time)

    def create_ticket(self, title, description):
        payload = {"title": title, "description": description}
        return self._request("POST", "/tickets", json=payload)

    def list_tickets(self, status=None):
        params = {"status": status} if status else None
        return self._request("GET", "/tickets", params=params)

    def get_ticket(self, ticket_id):
        return self._request("GET", f"/tickets/{ticket_id}")

    def update_ticket(self, ticket_id, **kwargs):
        """kwargs: title, description, status, resolution, comments"""
        payload = {k: v for k, v in kwargs.items() if v is not None}
        return self._request("PUT", f"/tickets/{ticket_id}", json=payload)

    def delete_ticket(self, ticket_id):
        return self._request("DELETE", f"/tickets/{ticket_id}")
