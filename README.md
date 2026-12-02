# Oldman River Dam - Sentinel-1 coregistered SLC stack (ISCE2)

Sentinel-1B descending track 71, IW2, VV, 144 dates (2017-02-26 to 2021-12-14), reference 2017-05-21.
Processed on ASF OpenSARlab with ISCE2 2.6.5 topsStack (slc workflow, NESD coregistration). The coregistered
SLCs and the radar geometry were then written to HDF5 with `load_slc_geometry.py` (loading step only, no further processing),
giving `slcStack.h5` (coregistered SLCs) and `geometryRadar.h5`.

**Data (slcStack.h5, geometryRadar.h5):** https://doi.org/10.5281/zenodo.24088874

| Notebook | What it does |
|---|---|
| `notebooks/00_Setup_oldman_isce2_environment` | builds the conda environment (`oldman_isce2_env.yml`, pinned versions) |
| `notebooks/01_Oldman_ISCE2_coregistered_SLC_stack` | bursts, orbits, DEM, ISCE2 topsStack, slcStack.h5 + geometryRadar.h5 |

The notebooks are saved with their printed outputs from the run.
`results/isce2/` holds the run's logs, ESD shifts, burst list, run files and quick-look figure.

## Full record: 174 dates (2014-11-15 to 2021-12-14)

Sentinel-1A/B descending track 71, IW2, VV, 174 dates from 2014-11-15 to 2021-12-14 (the descending period of
Farhadiani et al., 2026), reference 2017-05-21, coregistered again from scratch with ISCE2 2.6.5 topsStack
(`stackSentinel.py -W slc -C NESD -O 3`). The stack was written to HDF5 for 49.53–49.60 N, 113.96–113.83 W and then
cropped to the dam plus about 500 m (165 × 547 radar pixels).

**Data (version 2 of the Zenodo record above):** `slcStack_174dates_20141115_20211214.h5`,
`geometryRadar_174dates_20141115_20211214.h5` and the configuration files.

| File | What it does |
|---|---|
| `notebooks/01b_Oldman_ISCE2_full_record_174_dates` | bursts, orbits, DEM, ISCE2 topsStack for all 174 dates, repair of the merged SLCs damaged when the disk filled up, slcStack.h5 + geometryRadar.h5 |
| `notebooks/crop_174_to_dam.py` | crops the 174-date stack to the dam area (165 × 547 pixels) and checks the result |

The notebook is saved with its printed outputs from the run. The free-disk-space check in the SAFE-file cell stopped
once because the SAFE files of all 174 dates were already on disk; the following cells ran normally.
