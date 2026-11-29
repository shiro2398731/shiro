r"""代谢副本探针（2026-11-29）。

比较 baseline 与 use_metabolism=True（同存档、同 RNG、500 步）：
energy、leave 占比、位移、区域变化。
只在副本；不动真机。

Run: .\.venv\Scripts\python.exe tools\metabolism_probe.py
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.common import persist  # noqa: E402
from src.L5_cognition.stream import Stream  # noqa: E402

STEPS = 500
FIXED = Path("data/state/_audit_metabolism_fixed.pkl")


def run(metabolism: bool, cost: float = 0.02, recover: float = 0.001,
        fresh: float = 0.005, floor: float = 0.05, homeostatic: bool = False):
    cp = Path("data/state/_audit_metabolism.pkl")
    shutil.copyfile(FIXED, cp)
    st = Stream()
    assert persist.load_l5(st, name=cp.name)
    st.use_metabolism = bool(metabolism)
    if metabolism:
        st.metabolism_cost = float(cost)
        st.metabolism_recover = float(recover)
        st.metabolism_fresh = float(fresh)
        st.metabolism_floor = float(floor)
        st.metabolism_homeostatic = bool(homeostatic)
    e0 = float(st.energy)
    r0 = len(st.landscape.state_space.attractors())
    acts, energy, disp = [], [], []
    for _ in range(STEPS):
        x0 = np.asarray(st._st.x, dtype=float).copy()
        st.landscape.set_noise_amplitude(0.1957)
        st.step()
        acts.append(int(st._action))
        energy.append(float(st.energy))
        disp.append(float(np.linalg.norm(np.asarray(st._st.x, dtype=float) - x0)))
    try:
        cp.unlink()
    except FileNotFoundError:
        pass
    return {
        "energy_start": round(e0, 5),
        "energy_min": round(min(energy), 5),
        "energy_final": round(energy[-1], 5),
        "leave_share": round(float(np.mean(acts)), 3),
        "disp_mean": round(float(np.mean(disp)), 1),
        "regions_delta": len(st.landscape.state_space.attractors()) - r0,
    }


def main() -> int:
    if not FIXED.exists():
        shutil.copyfile(Path("data/state/l5.pkl"), FIXED)
    print("baseline ", run(False))
    for cost, rec, fresh in ((0.02, 0.001, 0.005),
                             (0.01, 0.003, 0.005),
                             (0.005, 0.002, 0.004),
                             (0.002, 0.001, 0.002)):
        print(f"cost={cost} rec={rec} fresh={fresh}",
              run(True, cost, rec, fresh))
    return 0


if __name__ == "__main__":
    sys.exit(main())
