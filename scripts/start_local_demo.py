import os
import secrets
import time

import uvicorn


if __name__ == "__main__":
    pairing_code = secrets.token_urlsafe(16)
    os.environ["EVIDENCEGRAPH_PAIRING_CODE"] = pairing_code
    os.environ["EVIDENCEGRAPH_PAIRING_EXPIRES_AT"] = str(int(time.time()) + 300)

    print(f"Local dashboard pairing code: {pairing_code}", flush=True)
    uvicorn.run("server.app:app", host="127.0.0.1", port=8080, proxy_headers=False)