# title: Normalize with one bound, on a patch that lies entirely outside it
# refs: main | 1512 | 1512p | 1510 | 1537 | 1518 | 1518p
from common import *

air = torch.full((1, 4, 4, 4), -1000.0)
bone = torch.linspace(1500, 2000, 64).reshape(1, 4, 4, 4)
noisy = torch.linspace(-1000, -900, 64).reshape(1, 4, 4, 4)


def values(options, tensor):
    result = tio.Normalize(out_min=0.0, out_max=1.0, **options)(tio.ScalarImage(tensor))
    low, high = result.data.min().item(), result.data.max().item()
    return f"output from {low:g} to {high:g}"


print("\nOutput range 0 to 1. Black is 0, white is 1.")
attempt("in_min=-200, all air (-1000)          ", lambda: values(dict(in_min=-200.0), air))
attempt("in_min=-200, air with noise (to -900) ", lambda: values(dict(in_min=-200.0), noisy))
attempt("in_max=400, all bone (1500 to 2000)   ", lambda: values(dict(in_max=400.0), bone))
attempt("in_min=-200, normal image (-1000, 500)", lambda: values(dict(in_min=-200.0), torch.linspace(-1000, 500, 64).reshape(1, 4, 4, 4)))
attempt("in_min=1, in_max=0 (typing error)     ", lambda: values(dict(in_min=1.0, in_max=0.0), torch.rand(1, 4, 4, 4)))
