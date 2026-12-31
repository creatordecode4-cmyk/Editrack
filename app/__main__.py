"""Start the app: uv run python -m app"""

import os
import sys

import uvicorn
from loguru import logger

if __name__ == "__main__":
    logger.remove()
    logger.add(sys.stderr, level=os.environ.get("LOG_LEVEL", "INFO"))
    port = int(os.environ.get("PORT", "7860"))
    print(f"\n  Dashboard: http://localhost:{port}\n  Band karne ke liye: Ctrl+C\n")
    # 127.0.0.1 keeps the app on this computer only.
    uvicorn.run("app.main:app", host="127.0.0.1", port=port, log_level="warning")
