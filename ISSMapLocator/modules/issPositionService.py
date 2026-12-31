import time

import requests

FETCH_EVERY_S = 5
TIMEOUT_S = 10


def get_iss_position():
    try:
        response = requests.get("http://api.open-notify.org/iss-now.json", timeout=TIMEOUT_S)
        try:
            position = response.json()["iss_position"]
        finally:
            response.close()
        return float(position["latitude"]), float(position["longitude"])
    except Exception as e:
        print("Could not fetch the ISS position:", e)
        return None, None


def maybe_fetch_iss(state):
    if time.time() - state.last_api_time < FETCH_EVERY_S:
        return
    lat, lon = get_iss_position()
    if lat is not None:
        state.target_lat = lat
        state.target_lon = lon
        if not state.located:
            state.current_lat, state.current_lon, state.located = lat, lon, True
    state.last_api_time = time.time()


def wrap_lon(lon):
    return (lon + 180) % 360 - 180


def interpolate_position(state):
    t = min(1, (time.time() - state.last_api_time) / FETCH_EVERY_S)
    state.current_lat += (state.target_lat - state.current_lat) * t
    state.current_lon = wrap_lon(state.current_lon + wrap_lon(state.target_lon - state.current_lon) * t)
