# AI-assisted (Claude), 2026-11-25, see ai_log.md
"""Environment check: core imports, torch gradients, GRIB2 decode."""
import importlib

import pytest

CORE = ["numpy", "pandas", "pyarrow", "scipy", "sklearn", "matplotlib",
        "requests", "torch", "lightgbm", "xarray", "eccodes", "cfgrib",
        "ipykernel"]


@pytest.mark.parametrize("name", CORE)
def test_import(name):
    importlib.import_module(name)


def test_torch_gradient():
    import torch
    x = torch.tensor(3.0, requires_grad=True)
    (x ** 2).backward()
    assert x.grad.item() == pytest.approx(6.0)


def test_grib2_roundtrip(tmp_path):
    """Write a synthetic GRIB2 field with eccodes, read it back with cfgrib."""
    import eccodes
    import numpy as np
    import xarray as xr

    path = tmp_path / "synthetic.grib2"
    gid = eccodes.codes_grib_new_from_samples("regular_ll_sfc_grib2")
    ni = eccodes.codes_get(gid, "Ni")
    nj = eccodes.codes_get(gid, "Nj")
    values = np.arange(ni * nj, dtype=float)
    eccodes.codes_set_values(gid, values)
    with open(path, "wb") as f:
        eccodes.codes_write(gid, f)
    eccodes.codes_release(gid)

    ds = xr.open_dataset(path, engine="cfgrib",
                         backend_kwargs={"indexpath": ""})
    var = next(iter(ds.data_vars.values()))
    assert np.allclose(var.values.ravel(), values)
