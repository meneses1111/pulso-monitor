import asyncio
import os
import sys

import uvicorn


def main():
    config = uvicorn.Config(
        "pulso.main:create_app",
        factory=True,
        host=os.getenv("PULSO_BIND_ADDRESS", "127.0.0.1"),
        port=int(os.getenv("UVICORN_PORT", "8091")),
        access_log=False,
    )
    # psycopg async uses selector-based sockets on Windows.
    loop_factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
    asyncio.run(uvicorn.Server(config).serve(), loop_factory=loop_factory)


if __name__ == "__main__":
    main()
