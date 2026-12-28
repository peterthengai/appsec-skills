"""Print a draft from a disposable public example. No real host integrations."""
from pathlib import Path
from tempfile import TemporaryDirectory

from evaluations.coordinator.fixture import request, state
from evaluations.discovery.fixture import authorize, grant
from evaluations.records.fixture import invoice
from utilities.coordinator import coordinate
from utilities.discovery import discover
from utilities.questions import invoice_view, library_view, render
from utilities.records import append, read


def exercise(count=3, withdraw=False, candidate=None):
    with TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        draft = append(root, *(candidate or invoice()))
        selection = request(draft.parent_ref)
        selection["sources"] = ["S1", "S2", "S3"][:count]
        plan = coordinate(root, selection, grant(), state=state, authorize=authorize)
        selection["base"] = plan["checkpoint"]
        if withdraw:
            selection["decision"] = "decline"
        result = discover(root, selection, grant(), state=state, authorize=authorize)
        tip = read(root)
        if tip.parent_ref != result["checkpoint"]:
            raise RuntimeError("Readback mismatch")
        return tip


if __name__ == "__main__":
    # Two separate histories pin the same initial evidence and different selections.
    design = invoice_view(exercise(2))
    print(render(design))
    print()
    print(render(invoice_view(exercise(), design)))
    print()
    print(render(invoice_view(exercise(withdraw=True))))
    print()
    desk = library_view(["L1", "L2"])
    print(render(desk))
    print()
    print(render(library_view(["L1", "L2", "L3"], desk)))
