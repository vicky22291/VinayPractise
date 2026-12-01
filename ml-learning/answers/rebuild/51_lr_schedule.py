"""Lab 51 rebuild: warmup plus cosine decay, and WSD (warmup-stable-decay), written from memory.

Reference body (answers only). The learner's stub is m11-training-dynamics/rebuild/51_lr_schedule.py.
Run, from the module folder:
    python rebuild/51_lr_schedule.py
check() compares every step with torch.optim.lr_scheduler (LinearLR, ConstantLR, CosineAnnealingLR and
SequentialLR), never with this lab's results.
"""
import math

import torch
from torch.optim.lr_scheduler import ConstantLR, CosineAnnealingLR, LinearLR, SequentialLR


def lr_at(step, total_steps, peak, warmup_steps, schedule="cosine", decay_steps=0, min_ratio=0.1):
    """The learning rate at optimizer step `step` (0-based) of a run with `total_steps` steps.

    floor = min_ratio * peak. Both schedules warm up linearly first, so that step 0 runs at peak / warmup_steps
    and the last warmup step (warmup_steps - 1) runs at peak.
    "cosine": then a half cosine from peak, at the first step after warmup, down to floor at the last step.
    "wsd": then peak until the last decay_steps steps, then a straight line from peak, at the first of them,
        down to floor at the last step.
    """
    floor = min_ratio * peak
    if step < warmup_steps:
        return peak * (step + 1) / warmup_steps
    if schedule == "cosine":
        j, n = step - warmup_steps, total_steps - warmup_steps - 1
        return floor + (peak - floor) * (1 + math.cos(math.pi * j / n)) / 2
    j = step - (total_steps - decay_steps)
    return peak if j < 0 else peak - (peak - floor) * j / (decay_steps - 1)


def torch_lrs(total_steps, peak, warmup_steps, schedule, decay_steps=0, min_ratio=0.1):
    """The same schedule built from torch's schedulers: the rate the optimizer holds at each step."""
    opt = torch.optim.SGD([torch.nn.Parameter(torch.zeros(1))], lr=peak)
    warm = LinearLR(opt, start_factor=1 / warmup_steps, end_factor=1.0, total_iters=warmup_steps - 1)
    if schedule == "cosine":
        later = [CosineAnnealingLR(opt, T_max=total_steps - warmup_steps - 1, eta_min=min_ratio * peak)]
        milestones = [warmup_steps]
    else:
        stable = total_steps - warmup_steps - decay_steps
        later = [ConstantLR(opt, factor=1.0, total_iters=stable),
                 LinearLR(opt, start_factor=1.0, end_factor=min_ratio, total_iters=decay_steps - 1)]
        milestones = [warmup_steps, warmup_steps + stable]
    sched = SequentialLR(opt, [warm, *later], milestones=milestones)
    rates = []
    for _ in range(total_steps):
        rates.append(opt.param_groups[0]["lr"])
        opt.step()
        sched.step()
    return rates


def check():
    cases = [(20, 1, 2, 0.1), (20, 4, 5, 0.1), (37, 5, 7, 0.0), (100, 10, 20, 0.1), (300, 30, 60, 0.05), (976, 97, 195, 0.1)]
    for total, warm, decay, ratio in cases:
        for schedule in ("cosine", "wsd"):
            ref = torch_lrs(total, 3e-3, warm, schedule, decay, ratio)
            mine = [lr_at(s, total, 3e-3, warm, schedule, decay, ratio) for s in range(total)]
            bad = [s for s, (a, b) in enumerate(zip(mine, ref)) if not math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-15)]
            assert len(mine) == total and not bad, \
                f"{schedule}, {total} steps, warmup {warm}, decay {decay}, min_ratio {ratio}: step {bad[0]} is {mine[bad[0]]}, torch {ref[bad[0]]}"
    print("check: PASS (12 schedules, every step matches torch.optim.lr_scheduler)")


if __name__ == "__main__":
    check()
