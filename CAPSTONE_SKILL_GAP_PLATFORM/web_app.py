"""Web dashboard entry point built on Python's standard library http.server."""

import os

from exception import SkillGapPlatformError
from run import build_application_context
from web import create_web_server


def main() -> None:
    """Wire application services and start the local web visualization dashboard."""
    host = os.getenv("WEB_HOST", "127.0.0.1")
    port = int(os.getenv("WEB_PORT", "8000"))
    try:
        context = build_application_context()
        server = create_web_server(context, host=host, port=port)
        print("==============================================")
        print(" SKILL-GAP PLATFORM WEB VISUALIZATION SERVER")
        print("==============================================")
        print(f"Open in your browser: http://{host}:{port}")
        print("Press Ctrl+C to stop the server.")
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nWeb server stopped cleanly.")
    except SkillGapPlatformError as exc:
        print(f"Startup failed: {exc}")


if __name__ == "__main__":
    main()
