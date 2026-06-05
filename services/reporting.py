import os
import sqlite3
from datetime import datetime

import httpx

from app.config import VEHICLE_DB


def _parse_timestamp(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, "%H:%M:%S.%f")
    except Exception:
        return None


def _traffic_level(avg_per_min):
    if avg_per_min <= 6:
        return "Low"
    if avg_per_min <= 12:
        return "Medium"
    return "High"


def _average_per_min(total, timestamps):
    if total <= 0:
        return 0.0
    if len(timestamps) >= 2:
        span = (max(timestamps) - min(timestamps)).total_seconds()
        minutes = max(span / 60.0, 1.0)
        return total / minutes
    return float(total)


def _compute_stats():
    if not VEHICLE_DB.exists():
        return {
            "total_vehicles": 0,
            "total_cars": 0,
            "total_trucks": 0,
            "total_pedestrians": 0,
            "avg_vehicles_per_min": 0.0,
            "avg_pedestrians_per_min": 0.0,
            "avg_per_min": 0.0,
            "avg_traffic": "Low",
        }

    conn = sqlite3.connect(VEHICLE_DB)
    try:
        try:
            rows = conn.execute(
                "SELECT vehicle_type, timestamp, description FROM vehicles"
            ).fetchall()
        except sqlite3.OperationalError:
            rows = conn.execute(
                "SELECT NULL, timestamp, description FROM vehicles"
            ).fetchall()
        try:
            ped_rows = conn.execute(
                "SELECT timestamp FROM pedestrians"
            ).fetchall()
        except sqlite3.OperationalError:
            ped_rows = []
    finally:
        conn.close()

    total = len(rows)
    total_cars = 0
    total_trucks = 0
    total_pedestrians = len(ped_rows)
    vehicle_timestamps = []
    pedestrian_timestamps = []
    combined_timestamps = []

    for vehicle_type, ts, desc in rows:
        key = (vehicle_type or "").lower()
        if not key:
            desc = (desc or "").lower()
            key = "truck" if "truck" in desc else "car" if "car" in desc else ""
        if key == "truck":
            total_trucks += 1
        elif key == "car":
            total_cars += 1
        parsed = _parse_timestamp(ts)
        if parsed:
            vehicle_timestamps.append(parsed)
            combined_timestamps.append(parsed)

    for (ts,) in ped_rows:
        parsed = _parse_timestamp(ts)
        if parsed:
            pedestrian_timestamps.append(parsed)
            combined_timestamps.append(parsed)

    avg_vehicles_per_min = _average_per_min(total, vehicle_timestamps)
    avg_pedestrians_per_min = _average_per_min(total_pedestrians, pedestrian_timestamps)
    avg_per_min = _average_per_min(total + total_pedestrians, combined_timestamps)

    return {
        "total_vehicles": total,
        "total_cars": total_cars,
        "total_trucks": total_trucks,
        "total_pedestrians": total_pedestrians,
        "avg_vehicles_per_min": round(avg_vehicles_per_min, 2),
        "avg_pedestrians_per_min": round(avg_pedestrians_per_min, 2),
        "avg_per_min": round(avg_per_min, 2),
        "avg_traffic": _traffic_level(avg_per_min),
    }


def _build_prompt(stats):
    return (
        "Generate a concise report for a dashcam vehicle dataset. "
        "Use the following metrics and summarize traffic conditions in plain academic language. "
        "Provide one short paragraph plus a bullet list of the metrics.\n\n"
        f"Total vehicles (cars + trucks): {stats['total_vehicles']}\n"
        f"Total cars: {stats['total_cars']}\n"
        f"Total trucks: {stats['total_trucks']}\n"
        f"Total pedestrians: {stats['total_pedestrians']}\n"
        f"Average overall per minute: {stats['avg_per_min']}\n"
        f"Average traffic level: {stats['avg_traffic']}\n"
    )


def _fallback_report(stats):
    return (
        "Report Summary: "
        f"A total of {stats['total_vehicles']} vehicles were logged, including "
        f"{stats['total_cars']} cars and {stats['total_trucks']} trucks. "
        f"Pedestrians logged: {stats['total_pedestrians']}. "
        f"Average traffic was {stats['avg_traffic']} at about {stats['avg_per_min']} total objects per minute.\n\n"
        "Metrics:\n"
        f"- Total vehicles: {stats['total_vehicles']}\n"
        f"- Total cars: {stats['total_cars']}\n"
        f"- Total trucks: {stats['total_trucks']}\n"
        f"- Total pedestrians: {stats['total_pedestrians']}\n"
        f"- Average overall per minute: {stats['avg_per_min']}\n"
        f"- Average traffic level: {stats['avg_traffic']}\n"
    )


def _gemini_endpoint(model):
    return f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def _gemini_payload(prompt):
    return {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 300,
        },
    }


def _extract_text(data):
    try:
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception:
        return ""


def generate_report():
    stats = _compute_stats()
    api_key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

    if not api_key:
        return stats, _fallback_report(stats)

    prompt = _build_prompt(stats)
    url = _gemini_endpoint(model)
    payload = _gemini_payload(prompt)

    try:
        response = httpx.post(url, params={"key": api_key}, json=payload, timeout=30.0)
        response.raise_for_status()
        text = _extract_text(response.json())
        if not text:
            return stats, _fallback_report(stats)
        return stats, text
    except Exception:
        return stats, _fallback_report(stats)
