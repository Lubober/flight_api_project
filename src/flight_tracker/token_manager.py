import logging
import os
from datetime import datetime, timedelta

import requests

logger = logging.getLogger(__name__)

TOKEN_URL = "https://auth.opensky-network.org/auth/realms/opensky-network/protocol/openid-connect/token"
TOKEN_REFRESH_MARGIN = 30


class TokenManager:
    def __init__(self):
        self.token = None
        self.expires_at = None

    def get_token(self):
        if self.token and self.expires_at and datetime.now() < self.expires_at:
            logger.warning("Using cached OpenSky token")
            return self.token

        return self._refresh()

    def _refresh(self):
        logger.warning("Requesting new OpenSky token")

        client_id = os.environ.get("OPENSKY_CLIENT_ID")
        client_secret = os.environ.get("OPENSKY_CLIENT_SECRET")

        if not client_id:
            raise RuntimeError("Missing OPENSKY_CLIENT_ID environment variable")

        if not client_secret:
            raise RuntimeError("Missing OPENSKY_CLIENT_SECRET environment variable")

        logger.warning(
            "OpenSky credentials found: client_id length=%s, client_secret length=%s",
            len(client_id),
            len(client_secret),
        )

        r = requests.post(
            TOKEN_URL,
            data={
                "grant_type": "client_credentials",
                "client_id": client_id,
                "client_secret": client_secret,
            },
            timeout=(30, 60),
        )

        logger.warning("OpenSky token response status: %s", r.status_code)

        if r.status_code != 200:
            logger.error("OpenSky token response body: %s", r.text[:500])

        r.raise_for_status()

        data = r.json()

        self.token = data["access_token"]

        expires_in = data.get("expires_in", 1800)

        self.expires_at = datetime.now() + timedelta(
            seconds=expires_in - TOKEN_REFRESH_MARGIN
        )

        logger.warning("OpenSky token acquired successfully")

        return self.token

    def headers(self):
        return {"Authorization": f"Bearer {self.get_token()}"}
