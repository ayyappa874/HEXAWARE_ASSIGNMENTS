"""Web dashboard entry point built on Python's standard library http.server."""

import os

from exception import AgroMarketPlatformError
from run import build_application_context
from web import create_web_server


def main() -> None:
    """Wire application services and start the local AgroMarket visualization dashboard."""
    host = os.getenv("WEB_HOST", "127.0.0.1")
    port = int(os.getenv("WEB_PORT", "8000"))
    try:
        context = build_application_context()
        server = create_web_server(context, host=host, port=port)
        print("==============================================")
        print(" AGROMARKET INTELLIGENCE WEB DASHBOARD")
        print("==============================================")
        print(f"Open in your browser: http://{host}:{port}")
        print("Press Ctrl+C to stop the server.")
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nWeb server stopped cleanly.")
    except AgroMarketPlatformError as exc:
        print(f"Startup failed: {exc}")


if __name__ == "__main__":
    main()
