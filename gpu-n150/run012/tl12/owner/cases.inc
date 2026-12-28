    extern int owner_case, ram_route(void), ram_count(void);
    for (owner_case = 1; owner_case <= ram_count(); ++owner_case) {
        alloc_fault=handles=frees=memory=0;
        (void)start(ram_route());
        CHECK(!depth && !refs && !rw && !locks && !handles);
    }
    outprint("PASS %d vgatext owner cases through NPE/Gate/LinuxKPI in RAM, mock driver and timer, 3 joined receipt cases\n", ram_count());
