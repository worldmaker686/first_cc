import json
import threading
import time
from pathlib import Path

from flask import Flask, render_template, jsonify
import schedule

from fetcher import update_papers, load_papers

app = Flask(__name__)

CONFIG_PATH = Path(__file__).with_name("config.json")


def read_config():
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


config = read_config()


@app.route("/")
def index():
    papers, updated_at = load_papers()
    return render_template(
        "index.html",
        papers=papers,
        updated_at=updated_at,
        category=config.get("category", "cs.AI"),
    )


@app.route("/refresh", methods=["POST"])
def refresh():
    ok = update_papers(config)
    return jsonify(ok=ok, error=None if ok else "获取论文失败，请检查网络或配置")


def run_scheduler():
    update_time = config.get("update_time", "08:00")
    schedule.every().day.at(update_time).do(lambda: update_papers(config))
    print(f"[Scheduler] Daily update scheduled at {update_time}")
    while True:
        schedule.run_pending()
        time.sleep(30)


if __name__ == "__main__":
    print("[Startup] Fetching papers for the first time...")
    update_papers(config)

    scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
    scheduler_thread.start()

    port = config.get("port", 5000)
    print(f"[Startup] Web server running at http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port, debug=False)
