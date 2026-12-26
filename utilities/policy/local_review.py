"""Reference gate for a sequential, local assessment. No workspace or network I/O."""

from copy import deepcopy
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Callable

from jsonschema import Draft202012Validator

_SCHEMA = Path(__file__).resolve().parents[2] / "schemas" / "authorization.schema.json"
_VALIDATOR = Draft202012Validator(json.loads(_SCHEMA.read_text(encoding="utf-8")))
_OPERATIONS = ("read", "record", "report", "local-model")


@dataclass(frozen=True)
class HostState:
    """Fresh attestation from a trusted host, never from assessment content."""

    active: bool
    local_inference: bool
    local_storage: bool
    offline_tools: bool


class LocalReview:
    """One assessment grant. Only a trusted host may construct a session."""

    def __init__(self, grant: dict, state: Callable[[str, str], HostState]):
        policy = deepcopy(grant)
        if not _VALIDATOR.is_valid(policy):
            raise ValueError("invalid-grant")
        self._assessment = policy["assessment"]
        self._grant = policy["grant"]
        self._sources = policy["sources"]
        self._state = state
        self._allowed = set.intersection(*(
            {(row["operation"], row["source"]) for row in layer}
            for layer in policy["permissions"].values()
        ))
        if any(row["source"] not in self._sources
               for layer in policy["permissions"].values() for row in layer):
            raise ValueError("unknown-source-binding")
        self._reads = policy["budget"]["maxReads"]
        self._bytes = policy["budget"]["maxBytes"]
        self._calls = policy["budget"]["maxLocalCalls"]
        self._revoked = False
        self._reviewed = set()

    def _check(self, operation, source):
        if self._revoked:
            return "revoked"
        if type(operation) is not str or operation not in _OPERATIONS:
            return "unsupported-operation"
        if type(source) is not str or (operation, source) not in self._allowed:
            return "outside-grant"
        classification = self._sources[source]
        if classification == "secret":
            return "secret-excluded"
        if classification in ("restricted", "unclassified") and operation != "read":
            return "restricted-output"
        return self.host_gap()

    def host_gap(self):
        """Check current host guarantees without granting access to any source."""
        if self._revoked:
            return "revoked"
        try:
            host = self._state(self._assessment, self._grant)
        except Exception:
            return "host-unavailable"
        if not isinstance(host, HostState):
            return "host-unavailable"
        if host.active is not True:
            self._revoked = True
            return "revoked"
        if not all(v is True for v in (host.local_inference, host.local_storage, host.offline_tools)):
            return "local-only-unverified"
        return None

    def plan_reads(self, sizes: dict[str, int]):
        """Check a proposed batch of public snapshot reads without consuming authority."""
        for source, size in sizes.items():
            gap = self._check("read", source)
            if gap:
                return gap
            if self._sources[source] != "public":
                return "classification-mismatch"
            if type(size) is not int or size <= 0:
                return "invalid-size"
        if not sizes or len(sizes) > self._reads or sum(sizes.values()) > self._bytes:
            return "read-budget"
        return None

    def plan_discovery(self, sizes: dict[str, int]):
        """Require both read and record for each public source in a local map."""
        gap = self.plan_reads(sizes)
        if gap:
            return gap
        return self.record_gap(sizes)

    def record_gap(self, sources):
        """Recheck permission for the host's separately authorized local checkpoint."""
        for source in sources:
            gap = self._check("record", source)
            if gap:
                return gap
        return None

    def _receipt(self, operation, source, gap=None):
        # Never reflect unknown identifiers, exception messages or assessment text.
        return {
            "assessment": self._assessment,
            "grant": self._grant,
            "operation": operation if type(operation) is str and operation in _OPERATIONS else "unknown",
            "source": source if type(source) is str and source in self._sources else None,
            "status": "blocked" if gap else "completed",
            "gap": gap,
            "remaining": {"reads": self._reads, "bytes": self._bytes, "localCalls": self._calls},
        }

    def review(self, source: str, read: Callable[[str, int], bytes]) -> dict:
        """Exercise the read boundary. The host binds the opaque ID and honors the byte cap."""
        gap = self._check("read", source)
        if gap:
            return self._receipt("read", source, gap)
        if not self._reads or not self._bytes:
            return self._receipt("read", source, "read-budget")
        self._reads -= 1
        limit = self._bytes
        self._bytes = 0  # Unknown consumption after a failed read must not restore capacity.
        self._reviewed.discard(source)
        try:
            data = read(source, limit)
        except Exception:
            return self._receipt("read", source, "read-failed")
        if type(data) is not bytes or not 0 < len(data) <= limit:
            return self._receipt("read", source, "invalid-read")
        self._bytes = limit - len(data)
        gap = self._check("read", source)
        if not gap:
            self._reviewed.add(source)
        return self._receipt("read", source, gap)

    def emit(self, operation: str, source: str, deliver: Callable[[dict], None]) -> dict:
        """Emit only a fixed receipt projection to a trusted, previously bound local sink."""
        gap = self._check(operation, source)
        if not gap and operation == "read":
            gap = "unsupported-operation"
        if not gap and source not in self._reviewed:
            gap = "read-required"
        if gap:
            return self._receipt(operation, source, gap)
        if operation == "local-model":
            if not self._calls:
                return self._receipt(operation, source, "call-budget")
            self._calls -= 1
        packet = {"assessment": self._assessment, "source": source, "read": "completed"}
        try:
            deliver(packet)
        except Exception:
            return self._receipt(operation, source, "delivery-unverified")
        return self._receipt(operation, source)
