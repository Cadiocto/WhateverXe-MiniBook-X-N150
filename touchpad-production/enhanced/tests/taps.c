/* End-to-end HID decoder + tap filter, deterministic monotonic test clock. */
#define HOST_SINK
#include "gestures.c"
static uint64_t now;
static int sample(int ms){
    now+=ms;feed();
    return tp_iichid_tap_filter(&core,raw+2,30,now,ev,&n);
}
static void down(int id,int x,int y){
    one(id,x,y,0);assert(!sample(12)&&!n);
}
static int lift(int ms){
    raw[3]&=~2;
    return sample(ms);
}
static void replay(char *file,char *clockfile){
    FILE *f=fopen(file,"rb"),*clock=fopen(clockfile,"r");
    assert(f&&clock);init();
    int frames=0,taps=0,zeros=0,left=0,right=0,up=0,block=0,motion=0;
    uint64_t then=0;
    while(fread(raw,1,32,f)==32){
        unsigned long long ms;
        assert(fscanf(clock,"%llu",&ms)==1&&ms>=then);
        frames++;
        if(!raw[0]){
            zeros++;
            clear();
            assert(!n);
        }else{
            int tap=sample((int)(ms-then));
            if(raw[29]||raw[28]>1)block=1;
            if(tap){
                assert(!block&&!motion&&!n&&raw[28]==1&&(raw[3]&3)==1);
                taps++;
            }
            for(size_t i=0;i<n;i++){
                if(ev[i].type==1||ev[i].type==2)motion=1;
                if(ev[i].type==3||ev[i].type==4){
                    if(!ev[i].value)up++;
                    else if(ev[i].type==3)left++;else right++;
                }
            }
            if(!(raw[3]&2)&&!raw[29])block=motion=0;
        }
        then=ms;
    }
    assert(feof(f)&&left+right==up);
    printf("replay frames=%d zero=%d physical=%d/%d UP=%d eligible taps=%d\n",
        frames,zeros,left,right,up,taps);
    fclose(f);fclose(clock);
}
int main(int argc,char **argv){
    if(argc>1){
        assert(argc%2==1);
        for(int i=1;i<argc;i+=2)replay(argv[i],argv[i+1]);
        return 0;
    }
    init();
    for(int id=0;id<16;id++)for(int dur=20;dur<=180;dur++){
        down(id,995,550);assert(!sample(11));
        assert(lift(dur-11)==(dur>=25&&dur<=170));assert(!n);
        assert(!sample(11)&&!n);
    }
    down(3,222,333);assert(!lift(56)); /* single-sample spike */
    down(7,101,300);
    begin(0);point(4,7,103,299);assert(!sample(12)&&!n);
    one(7,101,300,0);assert(lift(30));
    down(3,100,100);one(3,104,101,0);assert(!sample(13)&&!n);
    one(3,106,101,0);assert(!sample(12)&&n==2&&ev[0].value==6&&ev[1].value==1);
    one(3,100,100,0);assert(!sample(14)&&n==2&&!lift(22));
    down(3,100,100);
    for(int i=0;i<8;i++){
        one(3,100+2*(i%2),100,0);assert(!sample(10));
    }
    assert(core.ic_tap.reason==TP_TAP_MOVED&&!lift(20));
    down(3,100,100);assert(!sample(171)&&!lift(10));
    down(3,100,100);assert(!sample(12));raw[4]+=7;assert(!lift(22));
    down(3,100,100);assert(!sample(12));raw[3]=0x41;assert(!sample(25));
    down(3,100,100);raw[3]=0x32;assert(!sample(35));raw[3]=0x31;assert(!sample(22));
    down(3,100,100);assert(!sample(15));begin(0);assert(!sample(21));
    down(3,100,100);assert(!sample(15));clear();assert(!n);
    one(3,100,100,0);assert(!sample(20)&&!sample(20)&&!lift(25));
    down(3,100,100);assert(!sample(45));assert(lift(25));
    puts("PASS time 25..170, two samples, same ID in other slot, travel, displacement, lift, confidence, reset");
    for(int b=0;b<2;b++){
        down(7,b?800:121,550);
        raw[29]=1;assert(!sample(20)&&n==1&&(int)ev[0].type==3+b&&ev[0].value==1);
        one(7,430,330,1);assert(!sample(20)&&n==2);
        pair(0,0,550,180,1);assert(!sample(10)&&!n);
        pair(1,0,560,150,1);assert(!sample(10)&&n==2);
        raw[29]=0;assert(!sample(10)&&n==1&&(int)ev[0].type==3+b&&!ev[0].value);
        one(7,430,330,0);assert(!sample(10)&&!sample(11)&&!lift(15));
    }
    down(2,271,300);scroll(0,300,300);assert(!sample(10)&&!n);
    scroll(1,276,276);assert(!sample(10)&&n==1&&ev[0].type==5&&ev[0].value==1);
    scroll(0,300,300);assert(!sample(10)&&n==1&&ev[0].type==5&&ev[0].value==-1);
    one(2,271,300,0);assert(!sample(10)&&!sample(13)&&!lift(22));
    for(int i=0;i<100000;i++){
        down(7,203,250);assert(!sample(11));
        if(i%2){raw[29]=1;assert(!sample(10));raw[29]=0;assert(!sample(10));}
        assert(lift(19)==!(i%2));
    }
    init();arm();clear();
    puts("PASS 100000 alternating light/physical, left/right, drag, scroll, no tap on survivor or physical release");
}
