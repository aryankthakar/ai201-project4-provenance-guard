"""Provenance Guard — Flask API.

Endpoints:
  POST /submit   { text, creator_id }            -> classify content
  POST /appeal   { content_id, creator_reasoning} -> contest a classification
  GET  /log      [?limit=N]                       -> audit-log entries (JSON)

See planning.md for architecture and design decisions.
"""

import datetime
import uuid

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

import store
from scoring import combine_scores, make_label
from signals import llm_signal, stylometric_signal

load_dotenv()

app = Flask(__name__)

# Rate limiting: see README for reasoning behind these numbers.
limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=[],
    storage_uri="memory://",
)


def _now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


@app.route("/submit", methods=["POST"])
@limiter.limit("10 per minute;100 per day")
def submit():
    body = request.get_json(silent=True) or {}
    text = (body.get("text") or "").strip()
    creator_id = body.get("creator_id")

    if not text:
        return jsonify({"error": "field 'text' is required"}), 400
    if not creator_id:
        return jsonify({"error": "field 'creator_id' is required"}), 400

    # --- Detection signals ---
    llm = llm_signal(text)
    stylo = stylometric_signal(text)

    # --- Confidence scoring (LLM falls back to stylometrics on failure) ---
    combined, attribution = combine_scores(
        llm["ai_probability"], stylo["ai_probability"]
    )
    label = make_label(attribution, combined)

    content_id = str(uuid.uuid4())
    timestamp = _now()

    decision = {
        "content_id": content_id,
        "creator_id": creator_id,
        "timestamp": timestamp,
        "attribution": attribution,
        "confidence": combined,
        "llm_score": llm["ai_probability"],
        "llm_ok": llm["ok"],
        "llm_rationale": llm["rationale"],
        "stylometric_score": stylo["ai_probability"],
        "stylometric_metrics": stylo["metrics"],
        "label": label,
        "status": "classified",
        "text_preview": text[:120],
    }

    # Persist: state store + append-only audit log.
    store.save_content(content_id, decision)
    store.append_log({"event": "classify", **decision})

    return jsonify(
        {
            "content_id": content_id,
            "attribution": attribution,
            "confidence": combined,
            "label": label,
            "signals": {
                "llm": {
                    "ai_probability": llm["ai_probability"],
                    "ok": llm["ok"],
                    "rationale": llm["rationale"],
                },
                "stylometric": {
                    "ai_probability": stylo["ai_probability"],
                    "metrics": stylo["metrics"],
                },
            },
            "status": "classified",
        }
    )


@app.route("/appeal", methods=["POST"])
def appeal():
    body = request.get_json(silent=True) or {}
    content_id = body.get("content_id")
    reasoning = (body.get("creator_reasoning") or "").strip()

    if not content_id:
        return jsonify({"error": "field 'content_id' is required"}), 400
    if not reasoning:
        return jsonify({"error": "field 'creator_reasoning' is required"}), 400

    original = store.get_content(content_id)
    if original is None:
        return jsonify({"error": f"unknown content_id: {content_id}"}), 404

    updated = store.update_content_status(
        content_id,
        "under_review",
        extra={"appeal_reasoning": reasoning, "appealed_at": _now()},
    )

    # Log the appeal alongside the original decision for a human reviewer.
    store.append_log(
        {
            "event": "appeal",
            "content_id": content_id,
            "creator_id": original.get("creator_id"),
            "timestamp": _now(),
            "status": "under_review",
            "appeal_reasoning": reasoning,
            "original_attribution": original.get("attribution"),
            "original_confidence": original.get("confidence"),
            "original_llm_score": original.get("llm_score"),
            "original_stylometric_score": original.get("stylometric_score"),
        }
    )

    return jsonify(
        {
            "content_id": content_id,
            "status": "under_review",
            "message": (
                "Your appeal has been received and this content is now under "
                "review by a human moderator."
            ),
            "original_attribution": updated.get("attribution"),
            "original_confidence": updated.get("confidence"),
        }
    )


@app.route("/log", methods=["GET"])
def log():
    limit = request.args.get("limit", type=int)
    return jsonify({"entries": store.get_log(limit=limit)})


@app.route("/", methods=["GET"])
def index():
    return jsonify(
        {
            "service": "Provenance Guard",
            "endpoints": ["POST /submit", "POST /appeal", "GET /log"],
        }
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5002, debug=True)
