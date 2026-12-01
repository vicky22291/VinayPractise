"""Lab 52 rebuild: the top Hessian eigenvalue by power iteration on Hessian-vector products, written from memory.

Reference body (answers only). The learner's stub is m11-training-dynamics/rebuild/52_top_hessian_eig.py.
Run, from the module folder:
    python rebuild/52_top_hessian_eig.py
check() compares with the full Hessian from torch.autograd.functional.hessian and its largest eigenvalue from
torch.linalg.eigvalsh, on quadratics and tiny models, never with this lab's results.
"""
import math

import torch
from torch.func import functional_call


def top_hessian_eig(loss_fn, params, iters=200, seed=0):
    """The largest (most positive) eigenvalue of the Hessian of loss_fn() with respect to params, and its eigenvector.

    loss_fn() returns a scalar built from params (a list of tensors with requires_grad). Never form the Hessian:
    take the gradient once with create_graph=True, then get H v as the gradient of (gradient . v).
    Power iteration, v <- H v / |H v| for `iters` steps, finds the eigenvalue of largest size; its estimate is
    v . H v at the last step, with |v| = 1. If that estimate is negative, the largest eigenvalue is another one:
    run the same iteration on H + c I, with c = |estimate| (so each product is H v + c v), and subtract c from
    its estimate. Draw each random start with one torch.Generator().manual_seed(seed), in each parameter's dtype.
    Return (eigenvalue as a float, v as a list of tensors).
    """
    grads = torch.autograd.grad(loss_fn(), params, create_graph=True)
    gen = torch.Generator().manual_seed(seed)

    def power(shift):
        v = [torch.randn(p.shape, generator=gen, dtype=p.dtype) for p in params]
        norm = torch.sqrt(sum((t * t).sum() for t in v))
        v = [t / norm for t in v]
        lam = 0.0
        for _ in range(iters):
            hv = torch.autograd.grad(grads, params, grad_outputs=v, retain_graph=True)
            hv = [h + shift * t for h, t in zip(hv, v)]  # (H + shift I) v
            lam = sum((h * t).sum() for h, t in zip(hv, v)).item()
            norm = torch.sqrt(sum((h * h).sum() for h in hv))
            v = [h / norm for h in hv]
        return lam, v

    lam, v = power(0.0)
    if lam < 0:  # the largest in size is negative: shift it to 0 and find the largest again
        shift = -lam
        lam, v = power(shift)
        lam -= shift
    return lam, [t.detach() for t in v]


def full_hessian_eigs(model, x, loss_of_output):
    """All Hessian eigenvalues, ascending, of loss_of_output(model(x), weights by name), from the full Hessian over one flat parameter vector."""
    names = [n for n, _ in model.named_parameters()]
    shapes = [p.shape for p in model.parameters()]
    flat = torch.cat([p.detach().reshape(-1) for p in model.parameters()])

    def loss_of_flat(w):
        pieces, k = {}, 0
        for name, shape in zip(names, shapes):
            pieces[name] = w[k:k + shape.numel()].reshape(shape)
            k += shape.numel()
        return loss_of_output(functional_call(model, pieces, (x,)), pieces)

    return torch.linalg.eigvalsh(torch.autograd.functional.hessian(loss_of_flat, flat))


def check():
    torch.manual_seed(0)
    q = torch.linalg.qr(torch.randn(6, 6, dtype=torch.float64))[0]
    # 1. Quadratics with known Hessians: loss = w^T A w / 2, so H = A. In the second, a negative eigenvalue is the largest in size.
    for spectrum in ([9.0, 4.0, 2.0, 1.0, 0.5, -1.0], [9.0, 4.0, 2.0, 1.0, 0.5, -20.0]):
        a = q @ torch.diag(torch.tensor(spectrum, dtype=torch.float64)) @ q.T
        w = torch.randn(6, dtype=torch.float64, requires_grad=True)
        lam, v = top_hessian_eig(lambda: 0.5 * w @ a @ w, [w])
        assert math.isclose(lam, 9.0, rel_tol=1e-6), f"quadratic {spectrum}: {lam} vs the largest eigenvalue 9"
        assert abs(abs(float(v[0] @ q[:, 0])) - 1) < 1e-4, f"quadratic {spectrum}: the vector is not the top eigenvector"
    # 2. Tiny tanh MLPs with the squared error, against the full Hessian and eigvalsh. The last two subtract
    #    k |W1|^2 / 2, which makes the most negative eigenvalue the largest in size.
    for trial, k in ((0, 0.0), (1, 0.0), (2, 0.0), (3, 0.0), (4, 12.0), (5, 16.0)):
        torch.manual_seed(trial)
        x, y = torch.randn(30, 4, dtype=torch.float64), torch.randn(30, 3, dtype=torch.float64)
        model = torch.nn.Sequential(torch.nn.Linear(4, 5), torch.nn.Tanh(), torch.nn.Linear(5, 3)).double()
        with torch.no_grad():
            model[2].weight.mul_(3.0 + trial % 4)  # a larger output layer: a clear gap between the top two eigenvalues
        eigs = full_hessian_eigs(model, x, lambda out, w: 0.5 * ((out - y) ** 2).sum(1).mean() - 0.5 * k * (w["0.weight"] ** 2).sum())
        if k:
            assert -eigs[0] > eigs[-1], "fixture: the negative eigenvalue should be the largest in size"
        loss = lambda: 0.5 * ((model(x) - y) ** 2).sum(1).mean() - 0.5 * k * (model[0].weight ** 2).sum()
        lam, v = top_hessian_eig(loss, list(model.parameters()), iters=500, seed=trial)
        assert math.isclose(lam, eigs[-1].item(), rel_tol=1e-4), f"MLP {trial}: {lam} vs eigvalsh's largest {eigs[-1].item()}"
        assert len(v) == len(list(model.parameters())), "v must have one tensor per parameter"
    print("check: PASS (2 quadratics and 6 tiny MLPs, 3 of them with a dominant negative eigenvalue, match eigvalsh's largest)")


if __name__ == "__main__":
    check()
