/* Private host trial only. Keep the unmodified reader tests as a control. */
#define EDGE_TRIAL
#define main original_tests
#include "input11.c"
#undef main

struct record { int mask,x,y,z,w; };
static struct record seen[16];
static int count;
static void capture(InputInfoPtr p,int buttons,int dx,int dy,int dz,int dw){
    assert(p==nodes);
    if(buttons!=p->private->lastButtons || dx || dy || dz || dw){
        assert(count<16);
        seen[count++]=(struct record){buttons,dx,dy,dz,dw};
    }
    sink(p,buttons,dx,dy,dz,dw);
}
static void drain(void){
    vuidReadInput(nodes);
    assert(nodes[0].v.head==nodes[0].v.tail);
    nodes[0].v.head=nodes[0].v.tail=0;
}
static void expect(int i,int mask,int x,int y,int z,int w){
    assert(i<count);
    struct record r=seen[i];
    assert(r.mask==mask && r.x==x && r.y==y && r.z==z && r.w==w);
}
int main(void){
    /* Default option must leave even the known failure unchanged. */
    assert(original_tests()==0);
    Vuid *pad=&nodes[0].v;
    pad->preserveButtonEdges=TRUE;
    mice[0].PostEvent=capture;
    int cases=0;
    const int masks[]={4,2,1};
    for(int initial=0;initial<8;initial++)
    for(int stream=0;stream<1296;stream++)
    for(int breaks=0;breaks<8;breaks++){
        int ideal[4],n=0,state=initial,code=stream;
        count=0;
        mice[0].lastButtons=initial;
        for(int i=0;i<4;i++){
            int op=code%6;
            code/=6;
            int bit=masks[op/2];
            int next=op%2 ? state|bit : state&~bit;
            if(state!=next)ideal[n++]=next;
            state=next;
            put(0,BUT_FIRST+op/2,op%2);
            if(i==3 || (breaks&(1<<i)))drain();
        }
        assert(count==n && mice[0].lastButtons==state);
        for(int i=0;i<n;i++)expect(i,ideal[i],0,0,0,0);
        cases++;
    }
    mice[0].lastButtons=0;
    count=0;
    put(0,LOC_X_DELTA,-7);
    put(0,BUT_FIRST,1);
    put(0,LOC_X_DELTA,9);put(0,LOC_Y_DELTA,2);
    put(0,W,255);put(0,W+1,3);
    put(0,BUT_FIRST,0);put(0,LOC_Y_DELTA,-5);
    pad->interrupt=EINTR;
    drain();
    assert(count==5);
    expect(0,0,-7,0,0,0);expect(1,4,0,0,0,0);
    expect(2,4,9,-2,1,-3);expect(3,0,0,0,0,0);expect(4,0,0,5,0,0);
    count=0;
    put(0,BUT_FIRST,1);drain();
    for(int i=0;i<800;i++){
        count=0;
        put(0,LOC_X_DELTA,2);put(0,LOC_Y_DELTA,3);
        put(1,BUT_FIRST+2,i%2);put(1,LOC_X_DELTA,5);
        check(1,i%2,5,0,0);
        drain();
        assert(count==1);expect(0,4,2,-3,0,0);
    }
    nodes[1].v.interrupt=ENODEV;
    vuidReadInput(nodes+1);
    assert(nodes[1].v.removed==2 && !pad->removed);
    count=0;put(0,BUT_FIRST,0);drain();
    assert(count==1);expect(0,0,0,0,0,0);
    printf("PASS opt-in relative VUID cases=%d mixed=5 drag=800 parallel=800 defaults unchanged\n",cases);
    return 0;
}
