# Relative-pointer conversion core

This directory contains a small, transport-independent state machine for the
required one-finger mouse MVP. It is not yet a DDI driver or an I2C-HID client.

The future HID client must first decode the real Report Descriptor and choose a
single primary contact. It then supplies normalized samples to this core:

- `contact_present` says whether that primary contact is currently in range;
- `x` and `y` are the contact's absolute coordinates on the touch surface;
- `buttons` is a normalized physical button state, using the left/right masks.

The core keeps the previous contact coordinates and emits only `REL_X` and
`REL_Y` deltas. The first report of a contact establishes a baseline and does
not move the pointer. A lifted/lost contact invalidates the baseline, so a new
contact cannot jump the cursor. The core contains no absolute pointer event
kind or screen-coordinate conversion.

Button usages are intentionally not mapped here. The actual device Report
Descriptor must prove which usages represent physical left/right clicks (or
whether the clickpad exposes one physical switch only). The caller maps those
real fields into the normalized left/right bits. This code does not claim that
both physical buttons exist on the laptop until the descriptor is inspected.

Press/release events are emitted only on state transitions. `tp_pointer_reset`
synthesizes releases for any held buttons during detach/stop, preventing stuck
buttons. Invalid reports, delta overflow, and insufficient event capacity do
not partially update state.

## Local checks

```sh
cc -std=c99 -Wall -Wextra -Werror -pedantic -I. \
  tp_pointer_core.c test_tp_pointer_core.c -o /tmp/test_tp_pointer_core
/tmp/test_tp_pointer_core
python3 test-pointer-core.py
```

The Python harness compiles the baseline and four mutated implementations.
It requires the baseline tests to pass and the absolute-X, absolute-Y,
duplicate-button, and stale-contact-baseline mutants to fail. These are host
unit tests only; they do not prove kernel integration or physical hardware
operation.
