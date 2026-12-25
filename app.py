"""Unit converter API with JSON logs and Prometheus metrics."""
import json
import logging
import math
import os
import sys
import time
from datetime import datetime, timezone

from flask import Flask, Response, g, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from werkzeug.exceptions import HTTPException

STUDENT = os.getenv("STUDENT", "CHANGE_ME")
START_TIME = time.time()

# Each unit maps to (category, factor to the base unit of that category).
UNITS = {
    "m": ("length", 1.0),
    "km": ("length", 1000.0),
    "mile": ("length", 1609.344),
    "ft": ("length", 0.3048),
    "kg": ("mass", 1.0),
    "g": ("mass", 0.001),
    "lb": ("mass", 0.45359237),
}


class JsonFormatter(logging.Formatter):
    """Write every log record as one JSON object per line."""

    def format(self, record):
        entry = {
            "time": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "student": STUDENT,
        }
        entry.update(getattr(record, "fields", {}))
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry)


handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
log = logging.getLogger("unit-converter")
log.setLevel(logging.INFO)
log.handlers = [handler]
log.propagate = False

REQUESTS = Counter("http_requests_total", "HTTP requests", ["method", "endpoint", "status"])
LATENCY = Histogram("http_request_duration_seconds", "Response time in seconds", ["endpoint"])
INFO = Gauge("app_info", "Static information about the app", ["student"])
INFO.labels(student=STUDENT).set(1)

app = Flask(__name__)


def convert(value, source, target):
    """Convert value between two units; raise ValueError if impossible."""
    if source not in UNITS or target not in UNITS:
        raise ValueError("unknown unit")
    source_category, source_factor = UNITS[source]
    target_category, target_factor = UNITS[target]
    if source_category != target_category:
        raise ValueError(f"cannot convert {source_category} to {target_category}")
    return value * source_factor / target_factor


@app.before_request
def start_timer():
    g.start = time.perf_counter()


@app.after_request
def record_request(response):
    # Prometheus scrapes /metrics itself, so it is left out of the numbers.
    if request.path == "/metrics":
        return response
    endpoint = request.url_rule.rule if request.url_rule else "unmatched"
    duration = time.perf_counter() - g.start
    REQUESTS.labels(request.method, endpoint, response.status_code).inc()
    LATENCY.labels(endpoint).observe(duration)
    level = logging.INFO
    if response.status_code >= 500:
        level = logging.ERROR
    elif response.status_code >= 400:
        level = logging.WARNING
    log.log(level, "request handled", extra={"fields": {
        "method": request.method, "path": request.path,
        "status": response.status_code, "duration_ms": round(duration * 1000, 2),
    }})
    return response


@app.get("/health")
def health():
    return jsonify(status="ok", uptime_seconds=round(time.time() - START_TIME, 1))


@app.get("/units")
def units():
    return jsonify({name: category for name, (category, _) in UNITS.items()})


@app.get("/convert")
def convert_endpoint():
    source = request.args.get("from", "")
    target = request.args.get("to", "")
    try:
        value = float(request.args.get("value", ""))
        if not math.isfinite(value):
            raise ValueError("value must be a finite number")
        result = convert(value, source, target)
    except ValueError as error:
        return jsonify(error=str(error)), 400
    return jsonify({"value": value, "from": source, "to": target, "result": result})


@app.get("/simulate-error")
def simulate_error():
    """Fail on purpose, to show errors in the logs and on the dashboard."""
    raise RuntimeError("simulated failure")


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)


@app.errorhandler(Exception)
def handle_error(error):
    if isinstance(error, HTTPException):
        return jsonify(error=error.name), error.code
    log.error("unhandled exception", exc_info=error)
    return jsonify(error="internal server error"), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
