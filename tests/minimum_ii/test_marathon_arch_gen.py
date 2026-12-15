"""WP19-21 projection and independent validator checks for generalized fabrics."""

import pytest

from src.cgra_arch_generalization import (
    architecture_cases,
    projected_models,
    validate_architecture_mapping,
)


@pytest.mark.parametrize("name", tuple(architecture_cases()))
def test_o6_and_o6_prog_primary_projection_matches_o0(name):
    architecture = architecture_cases()[name]
    expected = projected_models(architecture, "O0", ii=3)
    assert expected
    assert projected_models(architecture, "O6", ii=3) == expected
    assert projected_models(architecture, "O6-Prog", ii=3) == expected


def test_mesh_has_no_wraparound_and_king_has_diagonal_links():
    cases = architecture_cases()
    assert 2 not in cases["mesh_non_torus"]["connections"][0]
    assert 4 in cases["king_8_neighbor"]["connections"][0]


@pytest.mark.parametrize("name", tuple(architecture_cases()))
def test_independent_validator_accepts_legal_mapping_on_every_architecture(name):
    arch = architecture_cases()[name]
    pes = [min(arch["ops"][node]) for node in ("u", "v", "w")]
    mapping = {node: (pe, time) for node, pe, time in zip(("u", "v", "w"), pes, range(3))}
    valid, reasons = validate_architecture_mapping(("u", "v", "w"), (), arch, 3, mapping)
    assert valid, reasons


def test_validator_accepts_asymmetric_and_shared_rf_capacity():
    arch = architecture_cases()["asymmetric_shared_rf"]
    valid, reasons = validate_architecture_mapping(
        ("u", "v"), (), arch, 2, {"u": (0, 0), "v": (1, 1)}
    )
    assert valid, reasons

    too_many = dict(arch, rf_capacity={"shared-a": 1, "local-c": 1})
    valid, reasons = validate_architecture_mapping(
        ("u", "v"), (), too_many, 2, {"u": (0, 0), "v": (1, 0)}
    )
    assert not valid
    assert any(reason["kind"] == "rf_capacity" for reason in reasons)


def test_validator_rejects_directed_link_and_unsupported_pe():
    arch = architecture_cases()["irregular_directed"]
    valid, reasons = validate_architecture_mapping(
        ("u", "v"), (("u", "v", 0),), arch, 2,
        {"u": (2, 0), "v": (0, 1)}, op_by_node={"v": "mul"},
    )
    assert not valid
    assert any(reason["kind"] == "connectivity" for reason in reasons)

    heterogeneous = architecture_cases()["heterogeneous_pe"]
    valid, reasons = validate_architecture_mapping(
        ("v",), (), heterogeneous, 2, {"v": (0, 0)}, op_by_node={"v": "mul"},
    )
    assert not valid
    assert any(reason["kind"] == "unsupported_op" for reason in reasons)

    valid_no_op, reasons_no_op = validate_architecture_mapping(
        ("u",), (), heterogeneous, 2, {"u": (1, 0)},
    )
    assert not valid_no_op
    assert any(reason["kind"] == "unsupported_op" for reason in reasons_no_op)
