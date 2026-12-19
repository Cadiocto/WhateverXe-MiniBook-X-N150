/* Resolve functions in the disposable guest. No display, devices or driver calls. */
#define __EXTENSIONS__ 1
#include <dlfcn.h>
#include <stdio.h>
#include <string.h>

int main(int argc, char **argv)
{
    void *handles[32];
    int i, bad = 0;
    if (argc < 3 || argc % 2 == 0 || argc > 65)
        return 2;
    for (i = 1; i < argc; i += 2) {
        const char *path = argv[i];
        void *h = dlopen(path, RTLD_NOW | RTLD_LOCAL);
        char *token;
        handles[i/2] = h;
        if (!h) {
            fprintf(stderr, "cannot load %s: %s\n", path, dlerror());
            bad = 1;
            continue;
        }
        printf("OPEN\t%s\n", path);
        for (token = strtok(argv[i+1], ","); token; token = strtok(NULL, ",")) {
            Dl_info info;
            void *address = dlsym(h, token);
            if (!address || !dladdr(address, &info) || !info.dli_fname) {
                fprintf(stderr, "missing %s from %s\n",token,path);
                bad = 1;
            } else {
                printf("SYMBOL\t%s\t%s\t%s\n", path, token, info.dli_fname);
            }
        }
        fflush(stdout);
    }
    for (i = (argc-3)/2; i >= 0; --i) {
        if (!handles[i])
            continue;
        if (dlclose(handles[i]) != 0) {
            bad = 1;
            continue;
        }
#ifdef TRACE_CLOSE
        printf("CLOSE\t%s\n",argv[2*i+1]);
        fflush(stdout);
#endif
    }
    return bad;
}
