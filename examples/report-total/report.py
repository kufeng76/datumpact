"""Offline station totals for one day, using synthetic response excerpts."""

# Based on examples/station-volume/tests/cases.yaml. Errors omit data.
STATIONS = {
    "S001": {"status": "OK", "data": {"vehicle_count": 3}},
    "S002": {"status": "OK", "data": {"vehicle_count": 0}},
    "S005": {"status": "NOT_READY"},
    "S009": {"status": "FORBIDDEN"},
    # Two additional stations invented for the all-zero example.
    "ZERO_A": {"status": "OK", "data": {"vehicle_count": 0}},
    "ZERO_B": {"status": "OK", "data": {"vehicle_count": 0}},
}


def total(first, second):
    """Return None if either station lacks a confirmed vehicle count."""
    result = 0
    for response in (first, second):
        if not isinstance(response, dict) or response.get("status") != "OK":
            return None
        data = response.get("data")
        if not isinstance(data, dict):
            return None
        count = data.get("vehicle_count")
        if type(count) is not int or count < 0:
            return None
        result += count
    return result


def show(left, right, note=""):
    first, second = STATIONS[left], STATIONS[right]
    result = total(first, second)
    if result is None:
        result = f"unavailable ({first['status']} + {second['status']})"
    print(f"{left} + {right} = {result}{note}")


if __name__ == "__main__":
    print("S002 has a confirmed zero. S005 has no manifest, so its count is unknown.")
    show("S001", "S002")
    show("ZERO_A", "ZERO_B", " (synthetic)")
    show("S002", "S005")
    show("S005", "S002")
    show("S001", "S009")
