#pragma D option quiet
#pragma D option bufsize=8m
BEGIN { nt=0; nr=0; ni=0; nw=0; np=0; nd=0; ng=0; ne=0; nb=0; }
sdt:tp_iichid::chuwi-read /nr < 32000/
{ nr++; printf("READ %d %d %d %d %d\n",timestamp,arg0,arg1,arg2,arg4); }
sdt:tp_iichid::chuwi-input /ni < 32000/
{ ni++; printf("INPUT %d %d %d %d %d\n",timestamp,arg0,arg1,arg2,arg4); }
sdt:tp_iichid::chuwi-wire /arg1 == 32 && nw < 32000/
{
    nw++;
    this->w=(uint8_t *)arg0;
    printf("WIRE %d %d %02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x%02x\n",timestamp,arg2,
        this->w[0],this->w[1],this->w[2],this->w[3],
        this->w[4],this->w[5],this->w[6],this->w[7],
        this->w[8],this->w[9],this->w[10],this->w[11],
        this->w[12],this->w[13],this->w[14],this->w[15],
        this->w[16],this->w[17],this->w[18],this->w[19],
        this->w[20],this->w[21],this->w[22],this->w[23],
        this->w[24],this->w[25],this->w[26],this->w[27],
        this->w[28],this->w[29],this->w[30],this->w[31]);
}
sdt:tp_iichid::chuwi-gesture /ng < 32000/
{ ng++; printf("MODE %d %d %d %d %d %d\n",timestamp,arg0,arg1,arg2,arg3,arg4); }
sdt:tp_iichid::chuwi-delta /ne < 64000/
{ ne++; printf("DELTA %d %d %d %d\n",timestamp,arg0,arg1,(int32_t)arg2); }
sdt:tp_iichid::chuwi-suppress /nb < 32000/
{ nb++; printf("SUPPRESS %d %d %d %d\n",timestamp,arg0,arg1,(int32_t)arg2); }
sdt:tp_iichid::chuwi-pressure /np < 32000/
{ np++; printf("PRESSURE %d %d %d\n",timestamp,arg0,arg1); }
sdt:tp_iichid::chuwi-drop /nd < 32000/
{ nd++; printf("DROP %d %d %d\n",timestamp,arg0,arg1); }
sdt:tp_iichid::chuwi-tap /nt < 32000/
{ nt++; printf("TAP %d %d %d %d %d %d\n",timestamp,arg0,arg1,arg2,arg3,arg4); }
tick-82s { exit(0); }
