"""Lab 49 rebuild: PPO's clipped surrogate loss, written from memory.

Write the body of ppo_clip_loss() (about 3 lines), then run: python rebuild/49_ppo_clip_loss.py
check() compares with torch.distributions.Categorical and torch autograd, never with the lab's results.
"""
import torch


def ppo_clip_loss(new_logp, old_logp, advantage, clip_eps):
    """PPO's clipped surrogate as a loss to minimize, averaged over the samples.

    new_logp: log pi_theta(a_t | s_t) under the policy being trained (carries the gradient).
    old_logp: log pi_old(a_t | s_t) from the policy that collected the batch (a constant).
    advantage: A_t, a constant. clip_eps: epsilon; float("inf") turns the clip off.
    With r = exp(new_logp - old_logp), return
        -mean( min( r * A, clip(r, 1 - eps, 1 + eps) * A ) ).
    """
    ratio = torch.exp(new_logp - old_logp)
    return -torch.min(ratio * advantage, torch.clamp(ratio, 1 - clip_eps, 1 + clip_eps) * advantage).mean()


def check():
    g = torch.Generator().manual_seed(49)
    logits = torch.randn(64, 3, generator=g, requires_grad=True)
    actions = torch.randint(0, 3, (64,), generator=g)
    adv = torch.randn(64, generator=g)
    logp = lambda: torch.distributions.Categorical(logits=logits).log_prob(actions)  # a fresh graph per use

    # 1. At ratio 1 (new policy = old policy) the gradient is the vanilla policy gradient, clip or no clip.
    vanilla, = torch.autograd.grad(-(logp() * adv).mean(), logits)
    for eps in (0.2, float("inf")):
        mine, = torch.autograd.grad(ppo_clip_loss(logp(), logp().detach(), adv, eps), logits)
        assert torch.allclose(mine, vanilla, atol=1e-6), f"eps {eps}: at ratio 1 the gradient differs from -mean(log pi * A)'s"

    # 2. Ratios pushed out of [0.8, 1.2] in each direction, against both signs of A.
    old = logp().detach()
    shift = torch.tensor([0.5, -0.5, 0.5, -0.5, 0.05, -0.05]).repeat(11)[:64]  # exp(+-0.5) is outside, exp(+-0.05) inside
    new = (old + shift).requires_grad_()
    loss = ppo_clip_loss(new, old, adv, 0.2)
    grad, = torch.autograd.grad(loss, new)
    r = torch.exp(shift)
    ref = -torch.minimum(r * adv, r.clamp(0.8, 1.2) * adv).mean()
    assert torch.allclose(loss, ref, atol=1e-6), f"loss {loss.item():.6f} vs the clipped surrogate {ref.item():.6f}"
    clipped = ((adv > 0) & (r > 1.2)) | ((adv < 0) & (r < 0.8))  # the min picks the flat, clipped term
    assert torch.all(grad[clipped] == 0), "the gradient must be exactly 0 where the clip is active"
    expected = -(r * adv) / len(adv)  # elsewhere it is the importance-weighted gradient, d(r A)/d new_logp = r A
    assert torch.allclose(grad[~clipped], expected[~clipped], atol=1e-6), "where the clip is not active, the gradient must be -r A / n"
    pessimistic = ((adv < 0) & (r > 1.2)) | ((adv > 0) & (r < 0.8))  # moved the wrong way: the min keeps the slope
    assert pessimistic.any() and torch.all(grad[pessimistic] != 0), "the min must keep the gradient when the ratio moved the wrong way"

    # 3. With the clip off, it is the importance-weighted surrogate -mean(r A).
    plain, = torch.autograd.grad(ppo_clip_loss(new, old, adv, float("inf")), new)
    assert torch.allclose(plain, -(r * adv) / len(adv), atol=1e-6), "with eps = inf the gradient must be -r A / n everywhere"
    print("check: PASS")


if __name__ == "__main__":
    check()
