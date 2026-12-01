"""Lab 45 rebuild: the symmetric InfoNCE loss over 2B views (SimCLR's NT-Xent), written from memory.

Write the body of info_nce() (about 6 lines), then run: python rebuild/45_info_nce.py
check() compares with torch.nn.functional.cross_entropy on a similarity matrix built with torch, value and
gradient, never with this lab's results.
"""
import math

import torch
import torch.nn.functional as F


def info_nce(z1, z2, tau):
    """The NT-Xent loss (normalized temperature-scaled cross-entropy) of SimCLR, averaged over all 2B views.

    z1, z2: (B, d) embeddings of two views of the same B items; row i of z1 and row i of z2 are a positive pair.
    Scale every row to unit length, stack the 2B rows, and form the (2B, 2B) matrix of cosine similarities / tau.
    Each row is an anchor: its partner is the positive, the other 2B - 2 rows are negatives, and its own
    similarity with itself is left out. The loss of one anchor is logsumexp over its 2B - 1 candidates minus the
    similarity / tau of its positive. Return the mean over the 2B anchors, a scalar. No F.cross_entropy.
    """
    n = len(z1)
    z = F.normalize(torch.cat([z1, z2]), dim=1)  # 2B unit rows
    s = (z @ z.T / tau).masked_fill(torch.eye(2 * n, dtype=torch.bool), float("-inf"))  # drop self-similarity
    partner = torch.cat([torch.arange(n, 2 * n), torch.arange(n)])  # row i pairs with i + B, and back
    return (torch.logsumexp(s, dim=1) - s[torch.arange(2 * n), partner]).mean()


def reference(z1, z2, tau):
    """The same loss through torch's own cross-entropy: each anchor's class is the index of its partner."""
    n = len(z1)
    z = torch.cat([F.normalize(z1, dim=1), F.normalize(z2, dim=1)])
    sim = (z @ z.T / tau).masked_fill(torch.eye(2 * n, dtype=torch.bool), float("-inf"))
    return F.cross_entropy(sim, (torch.arange(2 * n) + n) % (2 * n))


def check():
    g = torch.Generator().manual_seed(45)
    for b, d, tau in ((1, 4, 0.5), (2, 3, 1.0), (8, 16, 0.1), (64, 32, 0.5), (256, 64, 0.2)):
        z1 = (3 * torch.randn(b, d, generator=g, dtype=torch.float64)).requires_grad_()  # not unit length on purpose
        z2 = (z1.detach() + torch.randn(b, d, generator=g, dtype=torch.float64)).requires_grad_()
        where = f"B = {b}, d = {d}, tau = {tau}"
        mine, ref = info_nce(z1, z2, tau), reference(z1, z2, tau)
        assert mine.dim() == 0, f"{where}: return a scalar, got shape {tuple(mine.shape)}"
        assert torch.allclose(mine, ref, rtol=1e-9, atol=1e-12), f"{where}: loss {mine.item():.6f} vs cross_entropy {ref.item():.6f}"
        g_mine = torch.autograd.grad(mine, (z1, z2))
        g_ref = torch.autograd.grad(reference(z1, z2, tau), (z1, z2))
        assert all(torch.allclose(a, r, rtol=1e-8, atol=1e-12) for a, r in zip(g_mine, g_ref)), f"{where}: the gradient differs"
        swapped = info_nce(z2, z1, tau)
        assert torch.allclose(swapped, mine, rtol=1e-9), f"{where}: swapping the two views must not change the loss"
    z = torch.tensor([[1.0, 0.0], [0.0, 1.0]], dtype=torch.float64)  # by hand: B = 2, each view equals its partner
    by_hand = math.log(1 + 2 * math.exp(-1.0))  # candidates: the partner (cos 1) and two orthogonal rows (cos 0), tau 1
    assert abs(info_nce(z, z.clone(), 1.0).item() - by_hand) < 1e-9, "the hand-worked case log(1 + 2 / e) fails"
    print("check: PASS")


if __name__ == "__main__":
    check()
