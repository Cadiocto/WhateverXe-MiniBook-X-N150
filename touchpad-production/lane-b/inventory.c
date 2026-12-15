/* Offline descriptor inventory. Payload offsets exclude the Report ID. */
#include <stdio.h>
#include "tp_hid_layout.h"
static tp_hid_layout_t layout;
int main(int argc, char **argv)
{
    unsigned char data[4097];
    FILE *f;
    if (argc != 2 || !(f = fopen(argv[1], "rb"))) return 2;
    size_t n = fread(data, 1, sizeof (data), f);
    int bad = ferror(f);
    fclose(f);
    if (bad || !n || n == sizeof (data)) return 2;
    int err = tp_hid_layout_parse(data, n, &layout);
    if (err) {
        fprintf(stderr, "%s\n", tp_hid_layout_error_string(err));
        return 1;
    }
    for (unsigned i=0; i<layout.report_count; i++) {
        tp_hid_report_t *r=&layout.reports[i];
        printf("type=%u id=%u bits=%u bytes_with_id=%u\n", r->report_type,
            r->report_id, r->bit_length, (r->bit_length+7)/8+layout.uses_report_ids);
    }
    for (unsigned i=0; i<layout.field_count; i++) {
        tp_hid_field_t *p=&layout.fields[i];
        printf("type=%u id=%u offset=%u width=%u count=%u flags=%x signed=%u relative=%u logical=%lld..%lld",
            p->report_type,p->report_id,p->bit_offset,p->bit_width,p->report_count,
            p->main_item_flags,p->is_signed,p->is_relative,(long long)p->logical_minimum,
            (long long)p->logical_maximum);
        for (unsigned j=0; j<p->collection_depth; j++) {
            tp_hid_collection_ref_t *c=&p->collection_path[j];
            printf(" collection=%u/%x:%x-%x",c->collection_type,c->usage_page,c->usage_min,c->usage_max);
        }
        for (unsigned j=0; j<p->usage_count; j++) {
            tp_hid_usage_t *u=&layout.usages[p->usage_first+j];
            printf(" usage=%x:%x-%x",u->usage_page,u->usage_min,u->usage_max);
        }
        puts("");
    }
    return 0;
}
