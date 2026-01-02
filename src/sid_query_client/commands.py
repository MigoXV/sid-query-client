from __future__ import annotations

import os
from typing import Optional

import typer

from sid_query_client.ui import build_demo

app = typer.Typer(add_completion=False)


@app.command("serve")
def serve(
    host: str = typer.Option("127.0.0.1", help="Gradio server host."),
    port: Optional[int] = typer.Option(None, help="Gradio server port."),
    target: str = typer.Option(
        "127.0.0.1:50051", help="gRPC target for sid-query service."
    ),
    timeout: float = typer.Option(10.0, help="gRPC timeout in seconds."),
) -> None:
    os.environ["SID_QUERY_GRADIO_SERVER_NAME"] = host
    os.environ["SID_QUERY_GRPC_TARGET"] = target
    os.environ["SID_QUERY_GRPC_TIMEOUT"] = str(timeout)

    demo = build_demo()
    kwargs = {"server_name": host}
    if port is not None:
        kwargs["server_port"] = int(port)
    demo.launch(**kwargs)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
