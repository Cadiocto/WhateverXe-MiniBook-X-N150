"""Private SunOS Mesa 26.2.7 build only. Preserve signed sentinels and include widths."""
from pathlib import Path
import hashlib,json,sys
TARGETS={
 'gallium/drivers/softpipe/sp_setup.c':[
    ('[setup->softpipe->layer_slot]','[(int)setup->softpipe->layer_slot]',3),
    ('[setup->softpipe->viewport_index_slot]','[(int)setup->softpipe->viewport_index_slot]',3)],
 'compiler/nir/nir_lower_mediump.c':[('tex->src[map[c.match_src]]','tex->src[(int)map[c.match_src]]',1)],
 'compiler/nir/nir_validate.c':[('instr->src[info->bit_size_src]','instr->src[(int)info->bit_size_src]',1)],
 'intel/compiler/elk/elk_fs_visitor.cpp':[('outputs[vue_map->slot_to_varying[last_slot]]',
                                           'outputs[static_cast<int>(vue_map->slot_to_varying[last_slot])]',1)],
 'gallium/auxiliary/translate/translate_sse.c':[('p->const_to_reg[p->reg_to_const[i]]',
                                               'p->const_to_reg[(int)p->reg_to_const[i]]',1)],
 'util/format/texcompress_bptc_tmp.h':[('endpoints[bitfield->endpoint][bitfield->component]',
                                        'endpoints[(int)bitfield->endpoint][bitfield->component]',2)],
 'intel/decoder/intel_decoder.c':[
    ('#include <expat.h>','#include <expat.h>\n#include <inttypes.h>',1),
    ('int line_number;','uintmax_t line_number;',1),
    ('"%s:%d: error: "','"%s:%ju: error: "',1),
    ('line %ld col %ld byte %ld/%zu','line %ju col %ju byte %jd/%zu',1),
    ('XML_GetCurrentLineNumber(', '(uintmax_t)XML_GetCurrentLineNumber64(',2),
    ('XML_GetCurrentColumnNumber(', '(uintmax_t)XML_GetCurrentColumnNumber64(',1),
    ('XML_GetCurrentByteIndex(', '(intmax_t)XML_GetCurrentByteIndex64(',1)],
 'util/build_id.c':[('dladdr(addr, &info)','dladdr((void *)addr, &info)',1)],
 'util/u_dl.c':[('dladdr(func_proc, &info)','dladdr((void *)func_proc, &info)',1)]}


def transform(name,old):
    for before,after,count in TARGETS[name]:
        if old.count(before)!=count:
            raise ValueError('Mesa source drift '+name+' '+before)
        old=old.replace(before,after)
    return old


def apply(root,stream,edit):
    result={}
    for name in sorted(TARGETS):
        path=root/'src'/name
        old=path.read_text()
        new=transform(name,old)
        result[name]=[hashlib.sha256(s.encode()).hexdigest() for s in (old,new)]
        if edit is not None: edit(path,[(old,new)],stream)
    return result


if __name__=='__main__':
    print(json.dumps(apply(Path(sys.argv[1]),None,None),indent=2))
