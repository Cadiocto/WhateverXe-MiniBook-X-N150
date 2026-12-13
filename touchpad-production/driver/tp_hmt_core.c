#include "tp_hmt_core.h"
#include "tp_hid_field.h"

#ifdef _KERNEL
#include <sys/systm.h>
#else
#include <string.h>
#endif

static int
field_has_usage(const tp_hid_layout_t *layout, const tp_hid_field_t *field,
    uint16_t page, uint16_t usage)
{
    uint16_t i;

    for (i = 0; i < field->usage_count; i++) {
        const tp_hid_usage_t *entry =
            &layout->usages[field->usage_first + i];
        if (entry->usage_page == page && usage >= entry->usage_min &&
            usage <= entry->usage_max)
            return (1);
    }
    return (0);
}

static int
is_finger_field(const tp_hid_field_t *field)
{
    uint8_t i;

    if (field->collection_depth < 2)
        return (0);
    for (i = 0; i < field->collection_depth; i++) {
        const tp_hid_collection_ref_t *c = &field->collection_path[i];
        if (c->usage_page == TP_HMT_USAGE_PAGE_DIGITIZERS &&
            c->usage_min <= TP_HMT_USAGE_FINGER &&
            c->usage_max >= TP_HMT_USAGE_FINGER &&
            c->collection_type == 2)
            return (1);
    }
    return (0);
}

static const tp_hid_field_t *
find_field(const tp_hid_layout_t *layout, uint8_t report_id,
    uint16_t page, uint16_t usage, int require_finger, uint32_t offset)
{
    uint16_t i;

    for (i = 0; i < layout->field_count; i++) {
        const tp_hid_field_t *f = &layout->fields[i];
        if (f->report_type != TP_HID_REPORT_INPUT ||
            f->report_id != report_id || f->bit_offset != offset ||
            !field_has_usage(layout, f, page, usage))
            continue;
        if (require_finger && !is_finger_field(f))
            continue;
        if (!require_finger && is_finger_field(f))
            continue;
        return (f);
    }
    return (NULL);
}

static int
field_usage_order(const tp_hid_layout_t *layout, const tp_hid_field_t *f,
    uint16_t page, uint16_t usage, uint16_t *index)
{
    uint16_t i;

    for (i = 0; i < f->usage_count; i++) {
        const tp_hid_usage_t *u = &layout->usages[f->usage_first + i];
        if (u->usage_page == page && u->usage_min == usage &&
            u->usage_max == usage) {
            *index = i;
            return (1);
        }
    }
    return (0);
}

static int
extract_bits(const uint8_t *payload, size_t payload_length,
    uint32_t bit_offset, uint8_t bit_width, uint32_t *value)
{
    int64_t decoded;

    if (value == NULL || tp_hid_field_extract(payload, payload_length,
        bit_offset, bit_width, 0, &decoded) != TP_HID_FIELD_OK ||
        decoded < 0 || (uint64_t)decoded > UINT32_MAX)
        return (0);
    *value = (uint32_t)decoded;
    return (1);
}

tp_hmt_status_t
tp_hmt_configure_layout(const tp_hid_layout_t *layout,
    tp_hmt_device_t *device)
{
    const tp_hid_field_t *contact_count, *buttons, *scan_time;
    uint32_t slot_bases[TP_HMT_MAX_CONTACTS];
    uint16_t i, usage_index;
    size_t nslots = 0;

    if (layout == NULL || device == NULL)
        return (TP_HMT_EINVAL);
    memset(device, 0, sizeof (*device));

    /* Identify each Finger collection from its required absolute X field. */
    for (i = 0; i < layout->field_count; i++) {
        const tp_hid_field_t *f = &layout->fields[i];
        uint32_t base;
        size_t j;

        if (f->report_type != TP_HID_REPORT_INPUT || f->report_id == 0 ||
            !field_has_usage(layout, f, TP_HMT_USAGE_PAGE_GENERIC,
            TP_HMT_USAGE_X) || !is_finger_field(f) ||
            f->bit_width == 0 || f->bit_width > 32 ||
            f->report_count != 1 || f->bit_offset < 8U)
            continue;
        base = f->bit_offset - 8U;
        for (j = 0; j < nslots; j++) {
            if (slot_bases[j] == base)
                break;
        }
        if (j != nslots)
            continue;
        if (nslots == TP_HMT_MAX_CONTACTS)
            return (TP_HMT_EOVERFLOW);
        slot_bases[nslots++] = base;
        if (device->report_id == 0)
            device->report_id = f->report_id;
        else if (device->report_id != f->report_id)
            return (TP_HMT_EBAD_LAYOUT);
    }
    if (nslots == 0 || device->report_id == 0)
        return (TP_HMT_EBAD_LAYOUT);

    /* The target descriptor has 5 parallel slots; keep descriptor order. */
    for (i = 0; i < nslots; i++) {
        uint32_t base = slot_bases[i];
        const tp_hid_field_t *confidence_tip = find_field(layout,
            device->report_id, TP_HMT_USAGE_PAGE_DIGITIZERS,
            TP_HMT_USAGE_CONFIDENCE, 1, base);
        const tp_hid_field_t *contact_id = find_field(layout,
            device->report_id, TP_HMT_USAGE_PAGE_DIGITIZERS,
            TP_HMT_USAGE_CONTACT_ID, 1, base + 4U);
        const tp_hid_field_t *x = find_field(layout, device->report_id,
            TP_HMT_USAGE_PAGE_GENERIC, TP_HMT_USAGE_X, 1, base + 8U);
        const tp_hid_field_t *y = find_field(layout, device->report_id,
            TP_HMT_USAGE_PAGE_GENERIC, TP_HMT_USAGE_Y, 1, base + 24U);
        tp_hmt_contact_location_t *loc = &device->contacts[i];

        if (confidence_tip == NULL || contact_id == NULL || x == NULL ||
            y == NULL || confidence_tip->bit_width != 1 ||
            confidence_tip->report_count != 2 ||
            contact_id->bit_width == 0 || contact_id->bit_width > 8 ||
            x->bit_width == 0 || x->bit_width > 32 ||
            y->bit_width == 0 || y->bit_width > 32 ||
            !field_usage_order(layout, confidence_tip,
            TP_HMT_USAGE_PAGE_DIGITIZERS, TP_HMT_USAGE_CONFIDENCE,
            &usage_index) || usage_index != 0)
            return (TP_HMT_EBAD_LAYOUT);
        if (!field_usage_order(layout, confidence_tip,
            TP_HMT_USAGE_PAGE_DIGITIZERS, TP_HMT_USAGE_TIP_SWITCH,
            &usage_index) || usage_index != 1)
            return (TP_HMT_EBAD_LAYOUT);

        loc->confidence_bit = base;
        loc->tip_switch_bit = base + 1U;
        loc->contact_id_bit = contact_id->bit_offset;
        loc->x_bit = x->bit_offset;
        loc->y_bit = y->bit_offset;
        loc->contact_id_width = (uint8_t)contact_id->bit_width;
        loc->x_width = (uint8_t)x->bit_width;
        loc->y_width = (uint8_t)y->bit_width;
    }

    device->contact_slots = (uint8_t)nslots;
    contact_count = NULL;
    buttons = NULL;
    scan_time = NULL;
    for (i = 0; i < layout->field_count; i++) {
        const tp_hid_field_t *f = &layout->fields[i];
        if (f->report_type != TP_HID_REPORT_INPUT ||
            f->report_id != device->report_id || is_finger_field(f))
            continue;
        if (field_has_usage(layout, f, TP_HMT_USAGE_PAGE_DIGITIZERS,
            TP_HMT_USAGE_CONTACT_COUNT))
            contact_count = f;
        if (field_has_usage(layout, f, TP_HMT_USAGE_PAGE_BUTTON, 1))
            buttons = f;
        if (field_has_usage(layout, f, TP_HMT_USAGE_PAGE_DIGITIZERS,
            TP_HMT_USAGE_SCAN_TIME))
            scan_time = f;
    }
    if (contact_count == NULL || contact_count->bit_width == 0 ||
        contact_count->bit_width > 8 || contact_count->report_count != 1 ||
        buttons == NULL || buttons->bit_width != 1 ||
        buttons->report_count < 2 || buttons->report_count > 8)
        return (TP_HMT_EBAD_LAYOUT);

    device->contact_count_bit = contact_count->bit_offset;
    device->contact_count_width = (uint8_t)contact_count->bit_width;
    device->buttons_bit = buttons->bit_offset;
    device->buttons_width = (uint8_t)buttons->bit_width;
    device->buttons_count = (uint8_t)buttons->report_count;
    device->payload_bytes = 0;
    for (i = 0; i < layout->report_count; i++) {
        const tp_hid_report_t *r = &layout->reports[i];
        if (r->report_type == TP_HID_REPORT_INPUT &&
            r->report_id == device->report_id) {
            if ((r->bit_length % 8U) != 0)
                return (TP_HMT_EBAD_LAYOUT);
            device->payload_bytes = r->bit_length / 8U;
            break;
        }
    }
    if (device->payload_bytes == 0)
        return (TP_HMT_EBAD_LAYOUT);
    if (scan_time != NULL && scan_time->bit_width == 16 &&
        scan_time->report_count == 1) {
        device->has_scan_time = 1;
        device->scan_time_bit = (uint16_t)scan_time->bit_offset;
    }
    return (TP_HMT_OK);
}


tp_hmt_status_t
tp_hmt_configure(const uint8_t *descriptor, size_t descriptor_length,
    tp_hmt_device_t *device)
{
    tp_hid_layout_t layout;

    if (descriptor == NULL || device == NULL)
        return (TP_HMT_EINVAL);
    if (tp_hid_layout_parse(descriptor, descriptor_length, &layout) !=
        TP_HID_LAYOUT_OK) {
        memset(device, 0, sizeof (*device));
        return (TP_HMT_EBAD_LAYOUT);
    }
    return (tp_hmt_configure_layout(&layout, device));
}


tp_hmt_status_t
tp_hmt_decode(const tp_hmt_device_t *device, const uint8_t *report,
    size_t report_length, tp_hmt_frame_t *frame)
{
    tp_hmt_frame_t result;
    const uint8_t *payload;
    size_t payload_length;
    uint32_t value;
    uint8_t i;

    if (frame == NULL)
        return (TP_HMT_EINVAL);
    memset(frame, 0, sizeof (*frame));
    if (device == NULL || report == NULL || device->contact_slots == 0 ||
        device->contact_slots > TP_HMT_MAX_CONTACTS)
        return (TP_HMT_EINVAL);
    if (report_length < 2U || report[0] != device->report_id ||
        report_length != (size_t)device->payload_bytes + 1U)
        return (TP_HMT_EBAD_REPORT);

    memset(&result, 0, sizeof (result));
    result.report_id = device->report_id;
    payload = report + 1;
    payload_length = report_length - 1U;
    if (!extract_bits(payload, payload_length, device->contact_count_bit,
        device->contact_count_width, &value) ||
        value > device->contact_slots)
        return (TP_HMT_EBAD_REPORT);
    result.contact_count = (uint8_t)value;

    for (i = 0; i < device->buttons_count && i < 8U; i++) {
        if (!extract_bits(payload, payload_length,
            device->buttons_bit + (uint32_t)i * device->buttons_width,
            device->buttons_width, &value))
            return (TP_HMT_EBAD_REPORT);
        if (value != 0 && i == 0)
            result.buttons |= TP_HMT_BUTTON_LEFT;
        else if (value != 0 && i == 1)
            result.buttons |= TP_HMT_BUTTON_RIGHT;
    }

    for (i = 0; i < device->contact_slots; i++) {
        const tp_hmt_contact_location_t *loc = &device->contacts[i];
        tp_hmt_contact_t *contact = &result.contacts[i];
        uint32_t confidence, tip, id, x, y;

        if (!extract_bits(payload, payload_length, loc->confidence_bit,
            1, &confidence) || !extract_bits(payload, payload_length,
            loc->tip_switch_bit, 1, &tip) || !extract_bits(payload,
            payload_length, loc->contact_id_bit, loc->contact_id_width,
            &id) || !extract_bits(payload, payload_length, loc->x_bit,
            loc->x_width, &x) || !extract_bits(payload, payload_length,
            loc->y_bit, loc->y_width, &y))
            return (TP_HMT_EBAD_REPORT);

        contact->active = (uint8_t)(confidence != 0 && tip != 0);
        contact->contact_id = (uint8_t)id;
        contact->x = (int32_t)x;
        contact->y = (int32_t)y;
        if (contact->active)
            result.active_count++;
    }
    if (result.active_count > result.contact_count)
        return (TP_HMT_EBAD_REPORT);

    if (device->has_scan_time) {
        if (!extract_bits(payload, payload_length, device->scan_time_bit,
            16, &value))
            return (TP_HMT_EBAD_REPORT);
        result.scan_time = (uint16_t)value;
    }
    *frame = result;
    return (TP_HMT_OK);
}

const tp_hmt_contact_t *
tp_hmt_primary_contact(const tp_hmt_frame_t *frame)
{
    uint8_t i;

    if (frame == NULL)
        return (NULL);
    for (i = 0; i < TP_HMT_MAX_CONTACTS; i++) {
        if (frame->contacts[i].active)
            return (&frame->contacts[i]);
    }
    return (NULL);
}

const char *
tp_hmt_status_string(tp_hmt_status_t status)
{
    switch (status) {
    case TP_HMT_OK: return ("ok");
    case TP_HMT_EINVAL: return ("invalid argument");
    case TP_HMT_EBAD_LAYOUT: return ("unsupported HID layout");
    case TP_HMT_EBAD_REPORT: return ("invalid HID input report");
    case TP_HMT_EOVERFLOW: return ("contact slot overflow");
    default: return ("unknown");
    }
}
