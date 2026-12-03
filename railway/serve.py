"""Run the Mem0 API on one dual-stack socket. Railway's healthcheck and edge can arrive over
IPv4 while the dashboard reaches the API over the IPv6 private network; uvicorn's
`--host ::` goes through asyncio, which makes the socket IPv6-only (our Honcho template
never went healthy that way). A socket with IPV6_V6ONLY off takes both. Proxy headers are
trusted so the per-IP rate limits on /auth see the real client, not Railway's edge."""
import os
import socket
import sys

sys.path.insert(0, "/app")
os.chdir("/app")

import uvicorn  # noqa: E402

port = int(os.environ.get("PORT", "8000"))
sock = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
sock.bind(("::", port))
config = uvicorn.Config("main:app", proxy_headers=True, forwarded_allow_ips="*")
uvicorn.Server(config).run(sockets=[sock])
