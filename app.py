"""Run the GSoC Academy application locally.

Usage:
    python app.py
"""

import os

from academy import create_app

app = create_app({"ADMIN_USER_IDS": os.environ.get("ADMIN_USER_IDS", "")})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
