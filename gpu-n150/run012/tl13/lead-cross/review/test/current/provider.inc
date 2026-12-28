unsigned mask;
Event submit(void*, const Job& job, Ticket&) {
    assert(!renderSpace.image() && snapshots.tables.cpu == pageTables);
    assert(job.count==9 && job.bytes==768 && job.context && job.vm);
    mask=0;
    for (unsigned i=0;i<9;++i) if(job.objects[i].writable) mask|=(1u<<i);
    ++submitted;
    printf("reached host callback; writable-mask=0x%x; stops here\n",mask);
    return Event::Refused;
}
