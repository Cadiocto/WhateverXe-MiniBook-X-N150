"""A single, pinned user-space HID interface absent from system/header."""
from pathlib import Path
import hashlib
BASE=Path(__file__).resolve().parent/'upstream/illumos'
HID='sys/usb/clients/hid/hid.h'
LICENSE='OPENSOLARIS.LICENSE'
PINS={HID:'b7fca37206036d10c5389e675a1aaf6b00433699d1dce43d99cd49fdebd9dad9',
      LICENSE:'1ffb70c33c4f79f04e947facc5c7851f289609256aacb47fc115f700427d9520'}


def copy(destination,source=BASE):
    data={name:(source/name).read_bytes() for name in PINS}
    if {n:hashlib.sha256(b).hexdigest() for n,b in data.items()}!=PINS:raise ValueError('HID header drift')
    target=destination/HID
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb') as f:f.write(data[HID])
    return dict(PINS)
