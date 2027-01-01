import os
import secrets
import threading
import time

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field


router = APIRouter(prefix="/api/v3")
_lock = threading.Lock()
_session_token = ""
_session_expires_at = 0.0


class PairingRequest(BaseModel):
    code: str = Field(min_length=1, max_length=128)


def require_local_dashboard(request: Request) -> None:
    if (
        request.client is None
        or request.client.host != "127.0.0.1"
        or request.headers.get("host") != "127.0.0.1:8080"
        or request.headers.get("origin") != "http://127.0.0.1:8080"
    ):
        raise HTTPException(403, "Open the dashboard at http://127.0.0.1:8080")


@router.post("/local-session", status_code=204)
def pair_dashboard(body: PairingRequest, request: Request) -> Response:
    global _session_token, _session_expires_at
    require_local_dashboard(request)

    with _lock:
        expected = os.environ.get("EVIDENCEGRAPH_PAIRING_CODE", "")
        expiry = os.environ.get("EVIDENCEGRAPH_PAIRING_EXPIRES_AT", "")
        if (
            not expected
            or not expiry.isascii()
            or not expiry.isdigit()
            or time.time() >= int(expiry)
            or not secrets.compare_digest(body.code.encode(), expected.encode())
        ):
            raise HTTPException(401, "Pairing code is invalid or expired")

        os.environ.pop("EVIDENCEGRAPH_PAIRING_CODE", None)
        os.environ.pop("EVIDENCEGRAPH_PAIRING_EXPIRES_AT", None)
        _session_token = secrets.token_urlsafe(32)
        _session_expires_at = time.monotonic() + 1800

        response = Response(status_code=204, headers={"Cache-Control": "no-store"})
        response.set_cookie(
            "evidencegraph_local_session",
            _session_token,
            max_age=1800,
            httponly=True,
            samesite="strict",
            path="/api/v3",
        )
        return response


def require_paired_dashboard(request: Request) -> None:
    require_local_dashboard(request)
    supplied = request.cookies.get("evidencegraph_local_session", "")
    with _lock:
        if (
            not _session_token
            or time.monotonic() >= _session_expires_at
            or not secrets.compare_digest(supplied.encode(), _session_token.encode())
        ):
            raise HTTPException(401, "Pair the local dashboard first")