# Crop the 174-date stack to exactly the same dam area (the same radar pixels) as the 144-date stack.
# It only reads the two existing stacks and writes a NEW folder; nothing existing is changed or deleted.
import sys, shutil
import h5py, numpy as np
from pathlib import Path
from mintpy.utils import attribute as attr

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('/home/jovyan')
OLD  = ROOT / 'Oldman_River_Dam/coregistered_stack/inputs'          # 144 dates, dam box + 500 m
WIDE = ROOT / 'Oldman_River_Dam/coregistered_stack_174/inputs'      # 174 dates, wide area
NEW  = ROOT / 'Oldman_River_Dam/coregistered_stack_174_dam/inputs'  # 174 dates, dam box + 500 m (made here)
BASELINES = ROOT / 'oldman_isce2/stack_ALL174/baselines'

def dates_of(f):
    return [d.decode() if isinstance(d, bytes) else str(d) for d in np.ravel(f['date'][:])]

# ---- 1. find where the dam area sits inside the wide area (from latitude/longitude of every pixel) ----
with h5py.File(OLD / 'geometryRadar.h5', 'r') as f:
    lat_o, lon_o = f['latitude'][:].astype('f8'), f['longitude'][:].astype('f8')
with h5py.File(WIDE / 'geometryRadar.h5', 'r') as f:
    lat_w, lon_w = f['latitude'][:].astype('f8'), f['longitude'][:].astype('f8')
L, W = lat_o.shape
LW, WW = lat_w.shape
print(f'144-date grid: {L} x {W} pixels | 174-date grid: {LW} x {WW} pixels')

ci, cj = L // 2, W // 2                                   # centre pixel of the dam area
d = np.abs(lat_w - lat_o[ci, cj]) + np.abs(lon_w - lon_o[ci, cj])
wi, wj = np.unravel_index(np.nanargmin(d), d.shape)
r0, c0 = wi - ci, wj - cj
best = None
for dr in range(-5, 6):                                  # refine: the shift where all pixels agree best
    for dc in range(-5, 6):
        a, b = r0 + dr, c0 + dc
        if a < 0 or b < 0 or a + L > LW or b + W > WW:
            continue
        err = np.nanmedian(np.abs(lat_w[a:a + L, b:b + W] - lat_o) + np.abs(lon_w[a:a + L, b:b + W] - lon_o))
        if best is None or err < best[0]:
            best = (err, a, b)
if best is None:
    raise SystemExit('STOP: the dam area is not fully inside the 174-date area - send me this output.')
err, r0, c0 = best
box = (c0, r0, c0 + W, r0 + L)                            # x0, y0, x1, y1 (MintPy order)
err_m = err * 111e3
print(f'dam area found at rows {r0}-{r0 + L - 1}, columns {c0}-{c0 + W - 1} of the 174-date grid '
      f'(median position difference {err_m:.2f} m)')
if err_m > 1.0:
    raise SystemExit('STOP: the two grids do not line up pixel for pixel - send me this output.')

# ---- 2. check with the SLCs: the dates in both stacks must be (almost) identical after cropping ----
with h5py.File(OLD / 'slcStack.h5', 'r') as fo, h5py.File(WIDE / 'slcStack.h5', 'r') as fw:
    do, dw = dates_of(fo), dates_of(fw)
    shared = [x for x in do if x in dw]
    for x in sorted({'20170521', shared[1], shared[len(shared) // 2], shared[-1]} & set(shared)):
        a = fo['slc'][do.index(x)]
        b = fw['slc'][dw.index(x), r0:r0 + L, c0:c0 + W]
        sim = np.abs(np.vdot(b, a)) / np.sqrt(np.vdot(a, a).real * np.vdot(b, b).real)
        print(f'   {x}: similarity 144-date stack vs cropped 174-date stack = {sim:.3f} (1.000 = identical)')
        if sim < 0.8:
            raise SystemExit('STOP: the cropped SLCs do not match the 144-date stack - send me this output.')

# ---- 3. write the cropped files (every dataset with the full grid is cut; the rest is copied) ----
NEW.mkdir(parents=True, exist_ok=True)
for name in ['slcStack.h5', 'geometryRadar.h5']:
    with h5py.File(WIDE / name, 'r') as fi, h5py.File(NEW / name, 'w') as fo:
        meta = attr.update_attribute4subset(dict(fi.attrs), box, print_msg=False)
        for k, v in meta.items():
            fo.attrs[k] = v
        for ds in fi.keys():
            src = fi[ds]
            if src.ndim >= 2 and src.shape[-2:] == (LW, WW):
                if src.ndim == 3:
                    out = fo.create_dataset(ds, shape=(src.shape[0], L, W), dtype=src.dtype)
                    for i in range(src.shape[0]):                         # one date at a time (little memory)
                        out[i] = src[i, r0:r0 + L, c0:c0 + W]
                else:
                    out = fo.create_dataset(ds, data=src[r0:r0 + L, c0:c0 + W])
            else:
                out = fo.create_dataset(ds, data=src[()])
            for k, v in src.attrs.items():
                out.attrs[k] = v
    print(f'written {NEW / name}  {(NEW / name).stat().st_size / 1e6:.0f} MB')

if not (NEW / 'baselines').exists():                     # MiaplPy needs inputs/baselines
    shutil.copytree(BASELINES, NEW / 'baselines')
print('baselines folder:', len(list((NEW / 'baselines').iterdir())), 'dates')

# ---- 4. final check ----
with h5py.File(NEW / 'slcStack.h5', 'r') as f, h5py.File(NEW / 'geometryRadar.h5', 'r') as g:
    shape = f['slc'].shape
    same_geo = np.allclose(g['latitude'][:], lat_o, atol=1e-5) and np.allclose(g['longitude'][:], lon_o, atol=1e-5)
    print(f'\nnew stack: {shape[0]} dates, {shape[1]} x {shape[2]} pixels | LENGTH {f.attrs["LENGTH"]}, WIDTH {f.attrs["WIDTH"]}'
          f' | same pixels as the 144-date stack: {"YES" if same_geo else "NO"}')
ok = shape == (174, L, W) and same_geo
print('RESULT:', 'OK - the cropped 174-date stack is ready' if ok else 'NOT OK - send me this output')
