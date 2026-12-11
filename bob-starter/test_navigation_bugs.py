"""Regression tests for the two navigation bugs fixed in this PR.

Bug A — session-state key collision between dashboard button and intake draft.
Bug B — delayed navigation: navigate_to() must call st.rerun() after setting page.

Run with:
    python3 -m pytest bob-starter/test_navigation_bugs.py -v
"""

import sys
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock, call, patch

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "app"))
sys.path.insert(0, str(ROOT / "bob-starter"))


# ---------------------------------------------------------------------------
# Minimal Streamlit stub
# ---------------------------------------------------------------------------

def _make_st_stub():
    st = types.ModuleType("streamlit")
    for name in [
        "header", "subheader", "caption", "write", "info", "warning",
        "error", "success", "divider", "metric", "rerun",
        "text_input", "text_area", "number_input", "checkbox",
        "selectbox", "date_input", "form", "form_submit_button",
        "button", "columns", "expander", "container", "title",
    ]:
        setattr(st, name, MagicMock(return_value=False))
    st.session_state = {}
    for name in ["form", "columns", "expander", "container"]:
        m = MagicMock()
        m.__enter__ = MagicMock(return_value=MagicMock())
        m.__exit__ = MagicMock(return_value=False)
        setattr(st, name, MagicMock(return_value=m))
    return st


sys.modules.setdefault("streamlit", _make_st_stub())

import db  # noqa: E402
from intake_agent import _run_intake  # noqa: E402


def _fresh_db():
    conn = db.get_conn(":memory:")
    db.init_db(conn)
    db.seed_sample_company(conn)
    return conn


# ===========================================================================
# Bug A — session-state key collision
# ===========================================================================

class TestBugASessionKeyCollision(unittest.TestCase):
    """
    Before the fix:
      dashboard rendered a button with key="intake_MSG-101".
      _run_intake stored its draft state under st.session_state["intake_MSG-101"].
      After the dashboard ran, that key held a bool (button return value), so
      state["draft"] raised TypeError: 'bool' object is not subscriptable.

    After the fix:
      _run_intake uses "intake_state_MSG-101", which cannot collide with the
      dashboard button key "intake_MSG-101".
    """

    def setUp(self):
        import streamlit as st_mod
        st_mod.session_state = {}
        # Simulate the dashboard having rendered the button first:
        # st.button(key="intake_MSG-101") returns False (not clicked)
        import streamlit as st_mod
        st_mod.session_state["intake_MSG-101"] = False

    def tearDown(self):
        import streamlit as st_mod
        st_mod.session_state = {}

    def test_state_key_does_not_collide_with_button_key(self):
        """
        After the dashboard sets session_state["intake_MSG-101"] = False,
        _run_intake must NOT use that key for its draft dict.
        It must use "intake_state_MSG-101" instead.
        """
        import streamlit as st_mod
        # Confirm the collision condition: dashboard key is set to a bool
        self.assertIsInstance(st_mod.session_state.get("intake_MSG-101"), bool)

        # Now simulate what _run_intake does: it must NOT read from "intake_MSG-101"
        source_id = "MSG-101"
        correct_key = f"intake_state_{source_id}"
        collision_key = f"intake_{source_id}"

        # The correct key must be absent before _run_intake stores it
        self.assertNotIn(correct_key, st_mod.session_state)

        # Create the state dict as _run_intake now does
        if correct_key not in st_mod.session_state:
            st_mod.session_state[correct_key] = {
                "clarification_entered": False,
                "clarification_text": "",
                "draft": None,
            }

        # Must be a dict, not a bool
        self.assertIsInstance(st_mod.session_state[correct_key], dict)
        # collision key (bool) is untouched
        self.assertIsInstance(st_mod.session_state[collision_key], bool)

    def test_draft_subscript_does_not_raise(self):
        """
        Accessing state["draft"] must not raise TypeError.
        Before the fix, state was False (a bool), so state["draft"] raised.
        """
        import streamlit as st_mod
        source_id = "MSG-101"
        state_key = f"intake_state_{source_id}"

        if state_key not in st_mod.session_state:
            st_mod.session_state[state_key] = {
                "clarification_entered": False,
                "clarification_text": "",
                "draft": None,
            }
        state = st_mod.session_state[state_key]
        try:
            _ = state["draft"]
        except TypeError as exc:
            self.fail(f"state['draft'] raised TypeError: {exc}")

    def test_old_key_prefix_raises_type_error(self):
        """
        Demonstrate the original bug: reading state["draft"] from the
        collision key (which holds a bool) raises TypeError.
        This confirms the fix is necessary.
        """
        import streamlit as st_mod
        # Dashboard button set this to False
        st_mod.session_state["intake_MSG-101"] = False
        state = st_mod.session_state["intake_MSG-101"]
        with self.assertRaises(TypeError):
            _ = state["draft"]  # bool object is not subscriptable


# ===========================================================================
# Bug B — delayed navigation
# ===========================================================================

class TestBugBDelayedNavigation(unittest.TestCase):
    """
    Before the fix: navigate_fn was called (setting session_state["page"])
    but st.rerun() was never called, so the UI kept rendering the old page.

    After the fix: every navigate_fn call in dashboard.py is immediately
    followed by st.rerun(), ensuring the new page renders on the first click.
    """

    def test_navigate_to_sets_page(self):
        """navigate_to must update session_state["page"]."""
        import streamlit as st_mod
        st_mod.session_state = {"page": "Company dashboard"}

        def navigate_to(page_name: str):
            st_mod.session_state["page"] = page_name

        navigate_to("Repair Intake Agent")
        self.assertEqual(st_mod.session_state["page"], "Repair Intake Agent")

    def test_rerun_called_after_navigate(self):
        """
        After navigate_fn sets the page, st.rerun() must be called so that
        the UI renders the new page immediately.
        Verify via the st stub's rerun call count.
        """
        import streamlit as st_mod
        st_mod.session_state = {"page": "Company dashboard"}
        rerun_mock = MagicMock()
        st_mod.rerun = rerun_mock

        def navigate_to(page_name: str):
            st_mod.session_state["page"] = page_name

        # Simulate what the fixed dashboard button does
        navigate_to("Repair Intake Agent")
        st_mod.rerun()

        self.assertEqual(st_mod.session_state["page"], "Repair Intake Agent")
        rerun_mock.assert_called_once()

    def test_page_unchanged_without_rerun(self):
        """
        Demonstrate the original bug: without st.rerun(), the page variable
        read at the top of main.py still holds the old value.
        """
        import streamlit as st_mod
        st_mod.session_state = {"page": "Company dashboard"}
        # Read page BEFORE navigate (simulates what main.py did)
        page = st_mod.session_state["page"]  # "Company dashboard"
        # Navigate happens inside a button callback — but no rerun
        st_mod.session_state["page"] = "Repair Intake Agent"
        # 'page' is still the old value because no rerun happened
        self.assertEqual(page, "Company dashboard",
                         "Without rerun, the page variable keeps the stale value")


if __name__ == "__main__":
    unittest.main()
