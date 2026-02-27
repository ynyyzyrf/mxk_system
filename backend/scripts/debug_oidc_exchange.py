from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.core.external_auth import authorization_code_flow_exchange


def main() -> None:
    try:
        authorization_code_flow_exchange("dummy_code", None, client_auth="basic")
    except Exception as e:
        print("caught:", type(e).__name__, str(e))


if __name__ == "__main__":
    main()
