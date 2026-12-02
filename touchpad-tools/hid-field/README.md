# HID report bit-field extractor

Small, transport-independent helper for decoding a field after a HID report
layout has been determined from the device's actual Report Descriptor.

The helper uses HID's least-significant-bit-first field packing, accepts fields
up to 32 bits, supports signed and unsigned values, rejects truncated reports,
and leaves the output untouched on failure.

It deliberately does **not** assume an ACPI HID, I2C address, Report ID,
contact layout, or clickpad button mapping. It is not a Report Descriptor parser
and does not decide which field represents X, Y, Tip Switch, or a button.

## Host regression

\`\`\`sh
cc -std=c99 -Wall -Wextra -Werror -pedantic \\
  -I. tp_hid_field.c test_tp_hid_field.c -o test_tp_hid_field
./test_tp_hid_field
\`\`\`
