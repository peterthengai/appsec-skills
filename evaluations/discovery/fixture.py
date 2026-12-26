"""Simulated host permissions for public synthetic discovery only."""

from evaluations.coordinator.fixture import authorize as workspace_access, grant as read_grant


def grant():
    policy = read_grant()
    for layer in policy["permissions"].values():
        layer.extend([{**pair, "operation": "record"} for pair in layer])
    return policy


def authorize(operation, request):
    if operation == "discover":
        return workspace_access("read-history", request) and request["task"] == "appsec-discover"
    return workspace_access(operation, request)
