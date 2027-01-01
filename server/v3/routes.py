import os, secrets, time, threading
from collections import deque
from fastapi import APIRouter, Header, HTTPException, Request, Response
from .local_session import require_paired_dashboard
from server.engine import cases
from .engine import investigate
router=APIRouter(prefix='/api/v3')
_lock=threading.Lock()
_calls=deque()
_active=threading.BoundedSemaphore(2)

@router.post('/investigations/{case_id}/analyze')
def analyze(case_id: str, request: Request, response: Response,
            authorization: str = Header(default="")):
    token = os.getenv("EVIDENCEGRAPH_API_TOKEN", "")
    if len(token) < 32:
        raise HTTPException(503, "V3 access is not configured")

    if "authorization" not in request.headers and request.cookies.get("evidencegraph_local_session"):
        require_paired_dashboard(request)
    elif not secrets.compare_digest(authorization.encode(), ("Bearer " + token).encode()):
        raise HTTPException(401, "Unauthorized", headers={"WWW-Authenticate": "Bearer"})
    case=cases().get(case_id)
    if case is None: raise HTTPException(404,'Unknown synthetic case')
    with _lock:
        now=time.monotonic()
        while _calls and now-_calls[0]>=60: _calls.popleft()
        if len(_calls)>=10: raise HTTPException(429,'Request limit reached',headers={'Retry-After':'60'})
        if not _active.acquire(blocking=False): raise HTTPException(429,'Investigation capacity reached')
        _calls.append(now)
    try:
        response.headers['Cache-Control']='no-store'
        return investigate(case)
    finally: _active.release()
