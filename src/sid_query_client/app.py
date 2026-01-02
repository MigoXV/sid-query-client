from __future__ import annotations

import os

from sid_query_client.ui import build_demo


def main() -> None:
    demo = build_demo()
    server_name = os.getenv("SID_QUERY_GRADIO_SERVER_NAME", "127.0.0.1")
    server_port = os.getenv("SID_QUERY_GRADIO_SERVER_PORT")
    kwargs = {"server_name": server_name}
    if server_port:
        kwargs["server_port"] = int(server_port)
    demo.launch(**kwargs)


if __name__ == "__main__":
    main()
