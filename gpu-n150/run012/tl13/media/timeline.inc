// SPDX-License-Identifier: MIT
/* For one synchronous display consumer. UST/MSC and monotonic wall
 * timestamps are different domains. Audio is sampled before submit. */
static void
record_submit(struct n150_screen *s,int64_t begin,int64_t pts)
{
    struct n150_timeline *t=&s->trace;
    if (t->invalid || begin<0 || !s->submitted || s->submitted>N150_TRACE_ROWS) {
        t->invalid=1;
        return;
    }
    const struct n150_frame *f=s->frame;
    struct n150_stamp *row=&t->rows[s->submitted-1];
    if (s->submitted==1) {
        t->window=f->window;
        t->selector=f->selector;
        t->pixmap=f->pixmap;
        t->with_audio=!!s->audio_clock;
    } else {
        const struct n150_stamp *prev=row-1;
        if (prev->flags!=3 || f->serial!=prev->serial+1 || prev->complete>begin ||
            prev->idle>begin || f->window!=t->window || f->selector!=t->selector ||
            f->pixmap!=t->pixmap || t->with_audio!=!!s->audio_clock ||
            pts<=prev->video || (t->with_audio && s->last_audio_us<prev->audio))
            t->invalid=1;
    }
    *row=(struct n150_stamp){.submit=begin,.serial=f->serial,.video=pts,.audio=s->last_audio_us};
}

static void
record_event(struct n150_screen *s,const xcb_present_complete_notify_event_t *e)
{
    struct n150_timeline *t=&s->trace;
    if (t->invalid || !s->submitted || s->submitted>N150_TRACE_ROWS) {
        t->invalid=1;
        return;
    }
    struct n150_stamp *row=&t->rows[s->submitted-1];
    int64_t now=now_us();
    unsigned flag=e ? 1 : 2;
    if (now<row->submit || row->serial!=s->frame->serial || (row->flags&flag)) {
        t->invalid=1;
        return;
    }
    if (e) {
        if (!e->ust || !e->msc || (s->submitted>1 &&
            (e->ust<(row-1)->ust || e->msc<(row-1)->msc))) {
            t->invalid=1;
            return;
        }
        row->complete=now;
        row->mode=e->mode;
        row->ust=e->ust;
        row->msc=e->msc;
    } else {
        row->idle=now;
    }
    row->flags|=flag;
}

/* Export only after finish has drained the real release events. Any
 * incomplete run is rejected, including a full buffer plus one frame. */
int
n150_video_trace(FILE *out,const struct n150_screen *s)
{
    if (!out || !s || !s->trace.finished || s->trace.invalid ||
        !s->submitted || s->submitted>N150_TRACE_ROWS ||
        s->idle!=s->submitted || s->completed!=s->submitted || s->events)
        return -1;
    const struct n150_timeline *t=&s->trace;
    for (unsigned i=0;i<s->submitted;i++)
        if (t->rows[i].flags!=3)
            return -1;
    if (fputs("window,selector,pixmap,serial,mode,submit_us,complete_us,idle_us,"
              "ust_us,msc,target_msc,video_pts_us,audio_pts_us\n",out)==EOF)
        return -1;
    for (unsigned i=0;i<s->submitted;i++) {
        const struct n150_stamp *r=t->rows+i;
        const char *mode=r->mode==XCB_PRESENT_COMPLETE_MODE_COPY ? "Copy" :
            r->mode==XCB_PRESENT_COMPLETE_MODE_SKIP ? "Skip" : "SuboptimalCopy";
        if (fprintf(out,"%u,%u,%u,%u,%s,%lld,%lld,%lld,%llu,%llu,0,",
            t->window,t->selector,t->pixmap,r->serial,mode,(long long)r->submit,
            (long long)r->complete,(long long)r->idle,
            (unsigned long long)r->ust,(unsigned long long)r->msc)<0)
            return -1;
        if (t->with_audio) {
            if (fprintf(out,"%lld,%lld\n",(long long)r->video,(long long)r->audio)<0)
                return -1;
        } else if (fputs(",\n",out)==EOF) {
            return -1;
        }
    }
    return fflush(out) || ferror(out) ? -1 : 0;
}
