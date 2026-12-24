"""Run the GSoC Academy application locally.

Usage:
    python app.py
"""

from academy import create_app

app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
