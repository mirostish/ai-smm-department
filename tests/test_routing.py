from src.graph import route_after_editor
from src.config import MAX_REVISIONS


def test_approved():

    state = {
        "editorial_review": {
            "approved": True
        },
        "revisions": 0
    }

    assert route_after_editor(state) == "publisher"


def test_rejected():

    state = {
        "editorial_review": {
            "approved": False
        },
        "revisions": 0
    }

    assert route_after_editor(state) == "copywriter"


def test_last_revision():

    state = {
        "editorial_review": {
            "approved": False
        },
        "revisions": MAX_REVISIONS - 1
    }

    assert route_after_editor(state) == "copywriter"


def test_revision_limit():

    state = {
        "editorial_review": {
            "approved": False
        },
        "revisions": MAX_REVISIONS
    }

    assert route_after_editor(state) == "human_review"


def test_approved_at_limit():

    state = {
        "editorial_review": {
            "approved": True
        },
        "revisions": MAX_REVISIONS
    }

    assert route_after_editor(state) == "publisher"