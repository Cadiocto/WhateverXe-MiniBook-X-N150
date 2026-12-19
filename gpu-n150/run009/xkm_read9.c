/* Read the synthetic test map with the unmodified upstream XKM reader.
 * No connection to X11. The calling harness admits only known test inputs.
 */
#include <stdio.h>
#include <string.h>
#include <X11/Xlib.h>
#include <X11/XKBlib.h>
#include <X11/extensions/XKM.h>
#include <X11/extensions/XKBfile.h>

static void mods(const XkbModsRec *v) {
    printf("%u/%u/%u", v->mask, v->real_mods, v->vmods);
}

static const char *name(Atom a) {
    const char *s = XkbAtomGetString(NULL, a);
    return s ? s : "-";
}

int main(int argc, char **argv) {
    if (argc != 2) return 1;
    FILE *f = fopen(argv[1], "rb");
    if (!f) return 2;
    XkbInitAtoms(NULL);
    XkbFileInfo file = {0};
    unsigned missing = XkmReadFile(f, XkmLayoutRequired, 0, &file);
    if (fclose(f) || missing || file.type != XkmKeymapFile ||
        file.defined != XkmLayoutRequired) return 3;
    XkbDescPtr x = file.xkb;
    if (!x || x->dpy || !x->names || !x->names->keys || !x->map || !x->server ||
        x->min_key_code != 8 || x->max_key_code != 255 || x->map->num_types != 4)
        return 4;
    printf("sections %u codes %s types %s symbols %s\n", file.defined,
           name(x->names->keycodes), name(x->names->types), name(x->names->symbols));
    for (unsigned i = 0; i < x->map->num_types; ++i) {
        const XkbKeyTypeRec *t = &x->map->types[i];
        printf("type %s levels %u mods ", name(t->name), t->num_levels);
        mods(&t->mods);
        if (t->level_names)
            for (unsigned l = 0; l < t->num_levels; ++l)
                printf(" name %s", name(t->level_names[l]));
        for (unsigned j = 0; j < t->map_count; ++j) {
            const XkbKTMapEntryRec *m = &t->map[j];
            printf(" active %d level %u mods ", m->active, m->level);
            mods(&m->mods);
            if (t->preserve) {
                printf(" preserve ");
                mods(&t->preserve[j]);
            }
        }
        putchar('\n');
    }
    unsigned empty = 0;
    for (unsigned k = 8; k <= 255; ++k) {
        const char *key = x->names->keys[k].name;
        if (x->map->modmap[k] || XkbKeyHasActions(x, k)) return 5;
        if (k != 38) {
            if (memcmp(key, "\0\0\0\0", 4) || XkbKeyNumGroups(x, k) ||
                XkbKeyNumSyms(x, k) != 0 || x->server->explicit[k]) return 6;
            ++empty;
            continue;
        }
        if (XkbKeyNumGroups(x, k) != 1 || XkbKeyNumSyms(x, k) != 1) return 7;
        printf("key %u %.4s type %s explicit %u symbol %lu\n", k, key,
               name(XkbKeyKeyType(x, k, 0)->name), x->server->explicit[k],
               (unsigned long) XkbKeySym(x, k, 0));
    }
    printf("empty %u\n", empty);
    XkbFreeKeyboard(x, XkbAllComponentsMask, True);
    return 0;
}
