#pragma D option quiet
#pragma D option bufsize=8m
#pragma D option dynvarsize=8m
BEGIN { npu=0; nem=0; ns=0; nend=0; }
sdt:tp_iichid::chuwi-send /ns < 64000/
{
    ns++;
    born[arg1]=timestamp;
    printf("SEND %d %p %d %d\n", timestamp,arg1,arg2,(int32_t)arg3);
}
fbt::strrput:entry /born[arg1] != 0/
{
    this->q=(queue_t *)arg0;
    this->m=(mblk_t *)arg1;
    printf("HEAD %d %d %p %p %d %d %d\n",timestamp,born[arg1],arg1,arg0,
        this->q->q_count,this->q->q_hiwat,this->m->b_wptr-this->m->b_rptr);
    born[arg1]=0;
}
fbt::freemsg:entry /born[arg0] != 0/
{
    printf("FREE_BEFORE_HEAD %d %d %p\n", timestamp,born[arg0],arg0);
    born[arg0]=0;
}
sdt:tp_iichid::chuwi-sent /nend < 64000/
{ nend++; printf("SENT %d %d\n",timestamp,arg0); }
sdt:tp_iichid::chuwi-pulse /npu < 32000/
{ npu++; printf("PULSE %d %d %d %d\n",timestamp,arg0,(int32_t)arg1,arg2); }
sdt:tp_iichid::chuwi-empty /nem < 64000/
{ nem++; printf("EMPTY %d %d\n",timestamp,arg0); }
tick-82s { exit(0); }
