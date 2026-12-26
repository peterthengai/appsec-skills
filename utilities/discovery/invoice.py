"""Small, offline vocabulary for the public invoice exercise. No source evaluation."""

import re


# Normalize only approved public labels. Never project arbitrary text or identifiers.
_LABELS = {
    "customer": "customer", "invoice api": "invoice-api",
    "shared decision service": "shared-policy", "invoice store": "invoice-store",
}
_BOUNDARIES = {
    ("customer", "invoice-api"): "client-api",
    ("invoice-api", "customer"): "client-api",
    ("invoice-api", "shared-policy"): "delegated-decision",
    ("invoice-api", "invoice-store"): "storage",
}


def _diagram(text):
    """Read a directed path, design statements and optional opaque owner IDs."""
    path, *statements = text.removesuffix(".").split(". ")
    nodes = [_LABELS.get(label.strip()) for label in path.split("→")]
    edges = list(zip(nodes, nodes[1:]))
    if not edges or len(set(nodes)) != len(nodes) or any(edge not in _BOUNDARIES for edge in edges):
        return [], []
    owners = []
    actions = ["request"] * len(edges)
    for sentence in statements:
        owner = re.fullmatch(r"(invoice api|shared decision service|invoice store) is owned by (o[0-9]{1,8})", sentence)
        if owner:
            owners.append((_LABELS[owner[1]], owner[2].upper()))
        elif (sentence == "the api asks for a read decision before requesting a document from the invoice store"
              and ("invoice-api", "shared-policy") in edges):
            actions[edges.index(("invoice-api", "shared-policy"))] = "request-read-decision"
            edges.append(("invoice-api", "invoice-store"))
            actions.append("request-document")
        elif sentence == "the api returns the document to the customer":
            edges.append(("invoice-api", "customer"))
            actions.append("return-document")
        else:
            return [], []
    return [(src, dst, action) for (src, dst), action in zip(edges, actions)], owners


def _controller(text):
    """Recognize the bounded pseudocode grammar, including the order of calls."""
    lines = text.splitlines()
    if len(lines) < 3 or lines[:2] != [
        "controller excerpt (pseudocode)", "function download(customer, invoice):"
    ]:
        return []
    calls = []
    if len(set(lines)) != len(lines):
        return []
    for line in lines[2:]:
        if line == "    decision = sharedpolicy.evaluate(customer, 'read', invoice)":
            calls.append(("invoice-api", "shared-policy", "request-read-decision"))
        elif line == "    if decision != allow: return denied" and calls:
            if calls[-1][2] != "request-read-decision":
                return []
        elif line == "    return store.document(invoice)":
            calls.append(("invoice-api", "invoice-store", "request-document"))
            if line != lines[-1]:
                return []
        else:
            return []
    return calls


def map_inputs(inputs):
    """Build a cited map only from (verified evidence record, authorized bytes) pairs."""
    components, owners = {}, {}
    actors, assets, ownership, flows, covered, gaps = [], [], [], [], [], []

    def node(name, eid):
        if name == "customer":
            if eid not in actors:
                actors.append(eid)
        else:
            refs = components.setdefault(name, [])
            if eid not in refs:
                refs.append(eid)

    for item, data in inputs:
        eid, kind = item["id"], item["sourceType"]
        if len(data) > 4096:
            gaps.append({"subject": eid, "reason": "unmapped-input"})
            continue
        text = data.decode("utf-8", errors="replace").strip().lower()
        edges = []
        if kind == "diagram":
            edges, declarations = _diagram(text)
            for component, owner in declarations:
                node(component, eid)
                owners.setdefault(component, []).append({"owner": owner, "evidence": eid})
        elif kind == "controller":
            edges = _controller(text)
        elif kind == "requirement" and re.fullmatch(
            r"the (?:signed-in )?customer may download an invoice only when "
            r"the invoice belongs to that customer\.?", text
        ):
            node("customer", eid)
            assets.append(eid)
            ownership.append({"asset": "invoice", "owner": "customer", "basis": "required", "evidence": eid})
            covered.append(eid)
            continue
        if not edges:
            gaps.append({"subject": eid, "reason": "unmapped-input"})
            continue
        covered.append(eid)
        for src, dst, action in edges:
            node(src, eid)
            node(dst, eid)
            if action in ("request-document", "return-document") and eid not in assets:
                assets.append(eid)
            flows.append({
                "from": src, "to": dst, "action": action, "boundary": _BOUNDARIES[src, dst],
                "basis": "design" if kind == "diagram" else "pseudocode", "evidence": eid,
            })

    nodes = []
    for name, refs in sorted(components.items()):
        scope = {"invoice-api": "included", "shared-policy": "excluded"}.get(name, "unconfirmed")
        declarations = owners.get(name, [])
        ids = {d["owner"] for d in declarations}
        owner = next(iter(ids)) if len(ids) == 1 else None
        nodes.append({"id": name, "owner": owner, "ownerDeclarations": declarations,
                      "scope": scope, "evidence": refs})
        if not owner:
            reason = "component-owner-conflict" if ids else "component-owner-unknown"
            gaps.append({"subject": name, "reason": reason})
        if scope == "unconfirmed":
            gaps.append({"subject": name, "reason": "scope-unconfirmed"})
        if name == "shared-policy":
            gaps.append({"subject": name, "reason": "decision-rule-out-of-scope"})
    if "invoice-api" not in components:
        gaps.append({"subject": "invoice-api", "reason": "missing-component"})
    observed = {f["to"] for f in flows if f["basis"] == "pseudocode"}
    if not observed:
        gaps.append({"subject": "invoice-api", "reason": "implementation-unobserved"})
    else:
        intended = {f["to"] for f in flows if f["basis"] == "design" and f["from"] == "invoice-api"}
        for dependency in sorted((intended - observed) - {"customer"}):
            gaps.append({"subject": dependency, "reason": "design-call-unconfirmed"})
    if not actors:
        gaps.append({"subject": "invoice-api", "reason": "caller-unconfirmed"})
    if not ownership:
        gaps.append({"subject": "invoice", "reason": "ownership-unknown"})
    gaps.append({"subject": "deployment", "reason": "out-of-scope"})
    return {
        "components": nodes, "actors": [{"id": "customer", "evidence": actors}] if actors else [],
        "assets": [{"id": "invoice", "evidence": assets}] if assets else [],
        "ownership": ownership, "flows": flows, "gaps": gaps, "covered": covered,
    }
