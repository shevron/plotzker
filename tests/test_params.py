"""A broken design rule is reported. cadder's pytest plugin checks that the rules hold."""

import dataclasses

import pytest
from cadder.checks import DesignError

from plotzker import params


def test_check_design_raises_on_violation(monkeypatch):
    impossible = dataclasses.replace(params.REQ, y_travel=params.Y_AXIS.travel_avail + 1)
    monkeypatch.setattr(params, "REQ", impossible)
    with pytest.raises(DesignError, match="Y travel too short"):
        params.check_design()
