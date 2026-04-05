"""Development server entrypoint."""

import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    # 5050 avoids macOS AirPlay Receiver binding to 5000
    port = int(os.getenv("PORT", "5050"))
    app.run(host="0.0.0.0", port=port, debug=True)
