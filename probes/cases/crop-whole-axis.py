# title: Crop that removes a whole axis or more
# refs: main | 1541
from common import *

image = coordinates_image((10, 8, 6))[:1] + 1


def shape(**kwargs):
    def run():
        out = tio.Crop(**kwargs)(tio.Subject(t1=tio.ScalarImage(image))).t1
        return f"shape {tuple(out.data.shape)}, origin {[round(v, 1) for v in out.affine.origin]}"

    return run


print("\nImage of 10 x 8 x 6 voxels:")
attempt("  cropping=(2, 3, 0, 0, 0, 0), normal use", shape(cropping=(2, 3, 0, 0, 0, 0)))
attempt("  cropping=(0, 10, 0, 0, 0, 0), all of the first axis from the end", shape(cropping=(0, 10, 0, 0, 0, 0)))
attempt("  cropping=(10, 0, 0, 0, 0, 0), all of the first axis from the start", shape(cropping=(10, 0, 0, 0, 0, 0)))
attempt("  cropping=(6, 6, 0, 0, 0, 0), more than the axis holds", shape(cropping=(6, 6, 0, 0, 0, 0)))
attempt("  cropping=(0, 13, 0, 0, 0, 0), more than the axis holds", shape(cropping=(0, 13, 0, 0, 0, 0)))


def empty():
    out = tio.Crop(cropping=(0, 10, 0, 0, 0, 0))(tio.Subject(t1=tio.ScalarImage(image)))
    return type(tio.Normalize()(out)).__name__


attempt("\nNormalize after a crop that removed the whole axis", empty)


def undo():
    subject = tio.Subject(t1=tio.ScalarImage(image))
    out = tio.Crop(cropping=(2, 3, 1, 1, 0, 2))(subject)
    back = out.apply_inverse_transform().t1
    return tuple(back.spatial_shape), np.allclose(back.affine.numpy(), np.eye(4))


attempt("Crop and undo (shape, affine restored)", undo)
