# title: Flip(axes="Left") when the images of a subject are stored in different orientations
# refs: main | ready
import nibabel as nib

from common import *


def stored_as(codes):
    """The same anatomy, stored in another orientation."""
    affine = make_affine((1, 1, 1), origin=(0, 0, 0))
    image = nib.Nifti1Image(smooth_image((12, 12, 12), seed=0)[0].numpy(), affine)
    turn = nib.orientations.ornt_transform(
        nib.orientations.io_orientation(affine), nib.orientations.axcodes2ornt(codes)
    )
    image = image.as_reoriented(turn)
    return tio.ScalarImage(torch.as_tensor(np.array(image.dataobj))[None], affine=image.affine)


def in_ras(image):
    data = nib.Nifti1Image(image.data[0].numpy(), image.affine.numpy())
    return nib.as_closest_canonical(data).get_fdata()


original = in_ras(stored_as("RAS"))
flips = {name: np.flip(original, axis) for axis, name in enumerate(("left-right", "front-back", "head-foot"))}


def direction(image):
    data = in_ras(image)
    for name, flipped in flips.items():
        if np.allclose(data, flipped, atol=1e-3):
            return f"flipped {name}"
    return "not flipped" if np.allclose(data, original, atol=1e-3) else "something else"


subject = tio.Subject(t1=stored_as("RAS"), t2=stored_as("PIR"), t3=stored_as("LPS"))
out = tio.Flip(axes="Left")(subject)
print('\ntio.Flip(axes="Left") on one subject:')
for name in ("t1", "t2", "t3"):
    print(f"  {name}, stored as {''.join(subject[name].orientation)}: {direction(out[name])}")
batch = tio.SubjectsBatch.from_subjects([tio.Subject(t1=stored_as(c)) for c in ("RAS", "PIR")])
print("In a batch, one subject stored as RAS and one as PIR:")
for one in tio.Flip(axes="Left")(batch).unbatch():
    print(f"  {direction(one.t1)}")
