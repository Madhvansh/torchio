# title: Reversed parameter ranges
# refs: main | 1568 | 1568p
from common import *

x = torch.rand(1, 12, 12, 12)
print("\nReversed, must be refused when the transform is made:")
for label, build in {
    "Affine(degrees=(10, -10))": lambda: tio.Affine(degrees=(10, -10)),
    "Affine(scales=(1.1, 0.9, 1, 1, 1, 1))": lambda: tio.Affine(scales=(1.1, 0.9, 1, 1, 1, 1)),
    "Noise(std=(1, 0))": lambda: tio.Noise(std=(1, 0)),
    "Blur(std=(2, 1))": lambda: tio.Blur(std=(2, 1)),
    "Gamma(log_gamma=(0.3, -0.3))": lambda: tio.Gamma(log_gamma=(0.3, -0.3)),
    "Normalize(out_min=(1, 0))": lambda: tio.Normalize(out_min=(1, 0)),
    "Resample((3, 1))": lambda: tio.Resample((3, 1)),
    "BiasField(std=(1, 0))": lambda: tio.BiasField(std=(1, 0)),
    "Motion(degrees=(5, -5))": lambda: tio.Motion(degrees=(5, -5)),
}.items():
    attempt(f"  {label}", lambda b=build: f"accepted, runs: {type(b()(x)).__name__}")

print("\nMust keep working:")
for label, build in {
    "scalar": lambda: tio.Affine(degrees=10),
    "equal bounds (5, 5)": lambda: tio.Affine(degrees=(5, 5)),
    "negative range (-10, -5)": lambda: tio.Affine(degrees=(-10, -5)),
    "three values (10, -10, 5)": lambda: tio.Affine(degrees=(10, -10, 5)),
    "six values": lambda: tio.Affine(degrees=(-5, 5, 0, 0, -1, 1)),
    "Choice([3, 1])": lambda: tio.Affine(degrees=tio.Choice([3, 1])),
    "Choice with probabilities": lambda: tio.Blur(std=tio.Choice([2, 1], probabilities=[0.5, 0.5])),
    "Normal distribution": lambda: tio.Affine(degrees=torch.distributions.Normal(0, 5)),
    "Resample(target=(1, 2))": lambda: tio.Resample((1, 2)),
    "numpy numbers": lambda: tio.Affine(degrees=(np.float32(-5), np.float64(5))),
    "tensors": lambda: tio.Affine(degrees=(torch.tensor(-5.0), torch.tensor(5.0))),
}.items():
    attempt(f"  {label}", lambda b=build: f"runs: {type(b()(x)).__name__}")
