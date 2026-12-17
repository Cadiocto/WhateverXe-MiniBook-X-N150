#!/usr/bin/env python3
"""Extract exact API/capability TLV switch arms, run with checked bitmap writes.
Usage: python3 tl_firmware_parser.py generated/if_iwx.c [path to supplied API77 firmware]
The fixture never loads a kernel driver or writes a firmware file. Linux amd64 GCC/UBSan.
"""
import sys,tempfile,subprocess,struct
from pathlib import Path
src=Path(sys.argv[1]).read_text()
a=src.index('case IWX_UCODE_TLV_API_CHANGES_SET:')
b=src.index('case IWX_UCODE_TLV_SDIO_ADMA_ADDR:',a)
branches=src[a:b]
# Header constants/field types from exact generated source tree: 128/160 bits, two uint32 fields.
header=r'''
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <errno.h>
#define IWX_UCODE_TLV_API_CHANGES_SET 29
#define IWX_UCODE_TLV_ENABLED_CAPABILITIES 30
#define IWX_NUM_UCODE_TLV_API 128
#define IWX_NUM_UCODE_TLV_CAPA 160
#define howmany(x,y) (((x)+(y)-1)/(y))
#undef le32toh
#define le32toh(x) (x)
struct iwx_ucode_api {uint32_t api_index,api_flags;};
struct iwx_ucode_capa {uint32_t api_index,api_capa;};
struct iwx_softc {uint8_t sc_ucode_api[16],sc_enabled_capa[20];};
static int violations;
static void checked_bit(uint8_t *p,size_t n,int64_t i) {
 if(i<0 || (uint64_t)i>=8*n) {violations++;return;}
 p[i/8]|=(uint8_t)(1U<<(i%8));
}
#define setbit(p,i) checked_bit(p,sizeof(p),i)
static int parse(unsigned int type,uint32_t index,uint32_t flags) {
 struct iwx_softc device={0},*sc=&device;
 uint32_t words[2]={index,flags};void *tlv_data=words;
 size_t tlv_len=sizeof(words);int err=0;
 switch(type) {
'''
footer=r'''
 default:return EINVAL;
 }
 return err;
 parse_out:return err;
}
int main(int argc,char **argv) {
 unsigned int kind=(unsigned)strtoul(argv[1],0,10);
 uint32_t index=(uint32_t)strtoul(argv[2],0,10);
 uint32_t flags=(uint32_t)strtoul(argv[3],0,10);
 int expected=atoi(argv[4]);
 int rc=parse(kind,index,flags);
 printf("kind=%u rc=%d expected=%d out_of_bounds_bit_requests=%d\n",kind,rc,expected,violations);
 return rc!=expected || violations!=0;
}
'''
# Real firmware positive control: choose a valid high-bit API and capability word.
valid={29:(0,4254859259),30:(0,2649686911)}
if len(sys.argv)>2:
 data=Path(sys.argv[2]).read_bytes();p=88
 while p+8<=len(data):
  kind,n=struct.unpack_from('<II',data,p)
  if kind in valid and n==8:
   idx,flags=struct.unpack_from('<II',data,p+8)
   if flags & (1<<31):valid[kind]=(idx,flags)
  p+=8+((n+3)&~3)
with tempfile.TemporaryDirectory() as d:
 f=Path(d)/'parser.c';f.write_text(header+branches+footer)
 failures=0
 for sanitized in (False,True):
  exe=Path(d)/('ubsan' if sanitized else 'plain')
  args=['gcc','-std=gnu17','-O1','-g']
  if sanitized:args+=['-fsanitize=undefined','-fno-sanitize-recover=undefined']
  subprocess.run(args+[str(f),'-o',str(exe)],check=True)
  for kind in (29,30):
   idx,flags=valid[kind]
   cases=[(idx,flags,0,'valid_API77')] if sanitized else [(0xffffffff,1,22,'invalid_index'),(4 if kind==29 else 5,1,22,'upper_bound_control')]
   for idx,flags,want,label in cases:
    r=subprocess.run([str(exe),str(kind),str(idx),str(flags),str(want)],capture_output=True,text=True)
    print(('PASS' if not r.returncode else 'FAIL'),label,'kind',kind,'rc',r.returncode,flush=True)
    print((r.stdout+r.stderr).strip(),flush=True)
    failures+=bool(r.returncode)
 print('FAILURES='+str(failures))
 sys.exit(bool(failures))
