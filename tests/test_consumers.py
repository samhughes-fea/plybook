"""P5: the book's laminates in the tools that take them, and the ply table.

shell-fem (``KernelMeshBladeBuilder.build_layered``) and the section model
(``ThinWalledSection.from_layered_cut``) take ``PlyBook.laminate`` as their
``laminate_for(keys, thicknesses, z)`` callable; plybook imports neither. The
consumer checks run where those packages are installed and skip otherwise.
"""

import inspect
import math

import numpy as np
import pytest
from laminate_constitutive_model import FSDTModel, create_default_library

from implicit_geometry_kernel import Airfoil, BladeGeometry, Station
from implicit_geometry_kernel.mesh import apply_layer_extents, shell_mesh
from plybook import DesignMap, DesignVariable, PlyBook, PlyDefinition, PlyGroup, PlyStack, ply_table

HOST = "spar_cap_suction_surface"


@pytest.fixture(scope="module")
def geo():
    stations = [Station(0.0, 1.0, Airfoil.naca4("2424"), pitch_axis=0.3),
                Station(3.0, 0.7, Airfoil.naca4("2418"), pitch_axis=0.3)]
    return BladeGeometry(stations, "2D-F-LC-0R", 0.004, spar_cap_thickness=0.02, shear_web_thickness=0.004,
                         pitch_axis=0.3, trailing_edge="pinch")


@pytest.fixture(scope="module")
def book():
    lib = create_default_library()
    glass, carbon = lib.get("E-glass/epoxy"), lib.get("T300/5208")
    walls = [PlyDefinition(name, glass, 45.0) for name in (
        "skin", "skin_suction_surface", "skin_pressure_surface", "shear_web_0", "shear_web_1",
        "spar_cap_suction_surface", "spar_cap_pressure_surface")]
    return PlyBook([*walls, PlyDefinition("uc", carbon, 0.0, ply_thickness=0.001)])


def _wall_keys(book):
    """The kernel's wall labels to book keys: the label before ``:``."""
    def laminate_for(keys, thicknesses, z):
        return book.laminate(tuple(k.split(":")[0] for k in keys), thicknesses, z)
    return laminate_for


@pytest.fixture(scope="module")
def extents(book):
    stack = PlyStack([PlyGroup("uc", 3, 0.0, 2.4, n_end=1)])
    return stack.extents(book, (HOST,), (0.1, 0.9))


def test_ply_table_counts_each_ply_over_the_mesh(geo, book, extents):
    mesh = apply_layer_extents(shell_mesh(geo, h=0.3, sub_partitions=extents), geo, extents)
    covered = [i for i, keys in enumerate(mesh.layers) if any(k.startswith("uc") for k in keys)]
    keys = [mesh.layers[i] for i in covered]
    ts = [mesh.layer_thicknesses[i] for i in covered]
    nodes = np.asarray(mesh.nodes)

    def area(conn):
        p = nodes[list(conn)]
        return 0.5 * float(np.linalg.norm(np.sum(np.cross(p, np.roll(p, -1, axis=0)), axis=0)))

    areas = [area(mesh.elements[i]) for i in covered]
    rows = ply_table(book, keys, ts, areas)
    assert sorted(r.key for r in rows) == sorted({k for ks in keys for k in ks})
    plies = [r.ply for r in rows]
    assert plies == sorted(plies, key=list(book).index)  # the book's order, then the ply number
    assert [r.key for r in rows if r.ply == "uc"] == ["uc#1", "uc#2", "uc#3"]
    for r in rows:
        assert r.elements == sum(r.key in ks for ks in keys)
        assert 0.0 < r.min_thickness <= r.max_thickness
        assert r.mass == pytest.approx(r.volume * book[r.key].material.density)
    assert sum(r.volume for r in rows) == pytest.approx(sum(a * sum(t) for a, t in zip(areas, ts)))
    assert all(math.isnan(r.area) for r in ply_table(book, keys, ts))
    with pytest.raises(KeyError):
        ply_table(book, [("nope",)], [(0.001,)])
    with pytest.raises(ValueError, match="areas"):
        ply_table(book, keys, ts, areas[:-1])


def test_shell_fem_takes_the_book_per_element(geo, book, extents):
    builder_mod = pytest.importorskip("shell_fem.pre_processing.mesh_library.blade_kernel_mesh")
    if not hasattr(builder_mod.KernelMeshBladeBuilder, "build_layered"):
        pytest.skip("needs shell-fem with build_layered")
    from shell_fem import BladeBuilder

    mesh = apply_layer_extents(shell_mesh(geo, h=0.3, sub_partitions=extents), geo, extents)
    blade = BladeBuilder.from_shell_mesh(mesh, geo).build_layered(_wall_keys(book), FSDTModel())
    for i, (eid,) in enumerate(blade.source_elements):
        lam = blade.mesh.element(eid).laminate
        assert lam.thickness == pytest.approx(sum(mesh.layer_thicknesses[i]))
        assert lam.offset == pytest.approx(-mesh.eccentricity[i], abs=1e-15)


def test_the_section_model_takes_the_book_per_segment(geo, book, extents):
    asm = pytest.importorskip("anisotropic_section_model")
    if not hasattr(asm.ThinWalledSection, "from_layered_cut"):
        pytest.skip("needs anisotropic-section-model with from_layered_cut")
    from implicit_geometry_kernel.blade import BladeField, probe

    jet = probe(BladeField(geo, refine=False), 0.5)  # straight axis: s = z
    cut = jet.cut
    a = jet.layer_assignment(extents)
    assert a.covered.any()
    section = asm.ThinWalledSection.from_layered_cut(cut, a, _wall_keys(book))
    bare = asm.ThinWalledSection.from_layered_cut(cut, jet.layer_assignment([]), _wall_keys(book))
    assert section.EA != pytest.approx(bare.EA, rel=1e-3)


@pytest.mark.parametrize("side", ["suction", "pressure"])
def test_the_section_model_takes_the_kernels_fibre_angles(side):
    """V1, (R1.10): a geodesic on a cylinder keeps its start angle, so the rule's section is that of a constant angle."""
    asm = pytest.importorskip("anisotropic_section_model")
    from_geometry = pytest.importorskip("anisotropic_section_model.thin_walled.from_geometry")
    if "layer_angles" not in inspect.getsource(from_geometry):
        pytest.skip("needs an anisotropic-section-model that passes the kernel's fibre angles on")
    from implicit_geometry_kernel.blade import BladeField, probe
    from implicit_geometry_kernel.structure import GeodesicFrom

    circle = Airfoil.ellipse(1.0)
    blade = BladeGeometry([Station(z, 1.0, circle, pitch_axis=0.5) for z in (0.0, 2.0)], "2D-F-LC-0R", 0.004,
                          spar_cap_thickness=0.008, shear_web_thickness=0.004, pitch_axis=0.5, trailing_edge="pinch")
    jet = probe(BladeField(blade), 1.2)
    lib = create_default_library()
    walls = {label.split(":")[0] for seg in jet.cut.mid_surface().segments for label in seg.layers}

    def stiffness(angle, fibre=None):
        b = PlyBook([*(PlyDefinition(name, lib.get("E-glass/epoxy"), 45.0) for name in sorted(walls)),
                     PlyDefinition("tow", lib.get("T300/5208"), angle, ply_thickness=0.001, fibre=fibre)])

        def laminate_for(keys, thicknesses, z, angles=None):
            return b.laminate([k.split(":")[0] for k in keys], thicknesses, z, angles=angles)

        ex = PlyStack([PlyGroup("tow", 2, 0.6, 1.4)]).extents(b, [f"skin_{side}_surface:leading_edge"],
                                                              t_range=(0.35, 0.65))
        section = asm.ThinWalledSection.from_layered_cut(jet.cut, jet.layer_assignment(ex), laminate_for,
                                                         wall_bending="restrained")
        return _frame_b_stiffness(asm, section)

    ruled = stiffness(99.0, GeodesicFrom(math.radians(10.0), z0=1.0, n_tows=9))
    constant, own = stiffness(10.0), stiffness(99.0)
    assert np.abs(ruled - constant).max() < 1e-8 * np.abs(constant).max()
    assert np.abs(ruled - own).max() > 1e-2 * np.abs(constant).max()


@pytest.mark.parametrize("kind,step", [("thickness", 1e-5), ("angle", 1e-1)])
def test_the_section_models_ply_derivatives_chain_onto_the_design_map(geo, book, kind, step):
    """V6: on a web, whose stack stays centred, the chained derivative is that of the rebuilt section."""
    asm = pytest.importorskip("anisotropic_section_model")
    sensitivity = pytest.importorskip("anisotropic_section_model.thin_walled.layup_sensitivity")
    from implicit_geometry_kernel.blade import BladeField, probe

    jet = probe(BladeField(geo, refine=False), 0.7)  # straight axis: s = z
    web = jet.cut.shell_graph().webs[0].name

    def section(m):
        a = jet.layer_assignment(m.stack.extents(m.book, (web,), (0.13, 0.88)))
        return a, asm.ThinWalledSection.from_layered_cut(jet.cut, a, _wall_keys(m.book), wall_bending="restrained")

    m, v = DesignMap(PlyStack([PlyGroup("uc", 4, 0.0, 2.4, n_end=1)]), book), DesignVariable(0, kind)
    a, s = section(m)
    ids = [w.laminate_id for w in s.geometry.walls]
    chained = np.zeros((6, 6))
    for r in m.layer_rates(v, a.layers, a.layer_shares, jet.cut.z, laminate_ids=ids):
        param = sensitivity.LayupParameter(r.laminate_id, r.ply, r.kind)
        assert param.label == r.label
        chained += r.rate * np.asarray(sensitivity.section_derivative(s.analysis, param).stiffness)
    up, down = (section(m.moved(v, m.value(v) + sign * step))[1] for sign in (1, -1))
    diff = (_frame_b_stiffness(asm, up) - _frame_b_stiffness(asm, down)) / (2 * step)
    assert np.abs(chained - diff).max() < 1e-3 * np.abs(diff).max()


def _frame_b_stiffness(asm, section):
    return np.asarray(asm.section_analysis.SectionAnalysis.from_thin_walled(section.analysis).stiffness)
