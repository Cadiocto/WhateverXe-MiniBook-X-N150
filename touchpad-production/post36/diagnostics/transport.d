#pragma D option quiet
#pragma D option bufsize=8m
sdt:tp_iichid::chuwi-read /nr < 32000/
{ nr++; printf("READ %d %d %d %d %d\n",timestamp,arg0,arg1,arg2,arg4); }
sdt:tp_iichid::chuwi-input /ni < 32000/
{ ni++; printf("INPUT %d %d %d %d %d\n",timestamp,arg0,arg1,arg2,arg4); }
sdt:tp_iichid::chuwi-wire /arg1 == 32 && nw < 32000/
{
    nw++;
    this->w=(uint8_t *)arg0;
    printf("PAD %d %d %d %d %d %d %d %d %d\n",timestamp,arg2,
        this->w[0]+256*this->w[1],this->w[2],this->w[3],
        this->w[4]+256*this->w[5],this->w[6]+256*this->w[7],this->w[28],this->w[29]);
}
sdt:tp_iichid::chuwi-pressure /np < 1000/
{ np++; printf("PRESSURE %d %d %d\n",timestamp,arg0,arg1); }
sdt:tp_iichid::chuwi-drop /nd < 1000/
{ nd++; printf("DROP %d %d %d\n",timestamp,arg0,arg1); }
tick-30s { exit(0); }
