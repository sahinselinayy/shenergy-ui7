from flask import Flask, jsonify, request, send_from_directory
import os
from model_data import load_assets_from_json, optimize_assets

app = Flask(__name__, static_folder="static")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_PATH = os.path.join(BASE_DIR, "assets.json")

@app.route("/")
def index():
    return send_from_directory(BASE_DIR, "index.html")

@app.route("/api/assets")
def api_assets():
    assets = load_assets_from_json(ASSETS_PATH)
    return jsonify({"ok": True, "items": assets})

@app.route("/api/optimize", methods=["POST"])
def api_optimize():
    try:
        payload = request.get_json(force=True, silent=True) or {}
        budget = int(payload.get("budget", 60))
        # UI index.html gönderimi: max_count
        max_count = int(payload.get("max_count", payload.get("max_results", 20)))

        assets = load_assets_from_json(ASSETS_PATH)
        selected, summary = optimize_assets(assets, budget=budget, max_count=max_count)

        return jsonify({"ok": True, "items": assets, "selected": selected, "summary": summary})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/static/<path:path>")
def static_files(path):
    return send_from_directory(os.path.join(BASE_DIR, "static"), path)

if __name__ == "__main__":
    # Mac'te çakışma yaşamamak için host=127.0.0.1 default, port=5000
    app.run(debug=True)
