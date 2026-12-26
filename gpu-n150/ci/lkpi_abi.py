"""Read the actual compiler ABI argument, including in drm_kms with no rb imports.
Host-only GNU binutils, GCC 14.3.0-oi-4. Reject unknown instruction sequences.
"""
import os
import re
import subprocess

ABI = 0x4e150005
CHECK = "linuxkpi_check"


def run(*args):
    p = subprocess.run(args, text=True, capture_output=True, env=dict(os.environ, LC_ALL="C"))
    if p.returncode or p.stderr:
        raise ValueError(f"{args[0]} rc={p.returncode} {p.stderr.strip()[:300]}")
    return p.stdout


def version(file, provider):
    fn = CHECK if provider else "_init"
    dis = run("objdump", "-d", "--no-show-raw-insn", "--disassemble="+fn, file)
    ins = [(int(addr,16), re.sub(r"\s+"," ",op.strip())) for addr,op in
           re.findall(r"^\s*([0-9a-f]+):\s+(.+)$",dis,re.M)]
    if not ins:
        raise ValueError(f"missing {fn} disassembly")
    if provider:
        idx, = [i for i,(_,op) in enumerate(ins) if re.fullmatch(r"cmp \$0x[0-9a-f]+,%esi",op)]
        if ins[idx+1][1].split()[0] not in ("je","jne"):
            raise ValueError("missing conditional ABI check")
    else:
        # Match exactly one text relocation, tied to the immediate of a direct call in _init.
        rel = run("readelf","-Wr",file)
        section = None
        sites = []
        for line in rel.splitlines():
            if line.startswith("Relocation section "):
                section = line.split("'")[1]
            if re.search(r"\blinuxkpi_check\b",line):
                cols = line.split()
                if (section != ".rela.text" or cols[2] not in ("R_X86_64_PC32","R_X86_64_PLT32")
                        or cols[4:] != [CHECK,"-","4"]):
                    raise ValueError("unrecognized check relocation")
                sites.append(int(cols[0],16))
        if len(sites) != 1:
            raise ValueError(f"{len(sites)} check relocations")
        call, = [i for i,(addr,op) in enumerate(ins) if addr+1 == sites[0] and op.startswith("call ")]
        if ins[call+1][1] != "test %eax,%eax" or ins[call+2][1].split()[0] not in ("je","jne"):
            raise ValueError("unrecognized return-value test")
        idx = call-1
        # GCC 14.3.0-oi-4 schedules the frame pointer setup after both
        # argument moves in drm_helpers. Accept only this entry prefix.
        # Neither the frame instruction nor a relocation may change ESI.
        if idx >= 0 and ins[idx][1] == "mov %rsp,%rbp":
            start = ins[0][0]
            if (call != 4 or ins[0][1] != "push %rbp" or
                    ins[2][1] != "mov $0x0,%rdi" or
                    [a-start for a,_ in ins[:5]] != [0,1,6,13,16]):
                raise ValueError("unrecognized frame setup")
            in_text = False
            prefix = []
            for line in rel.splitlines():
                if line.startswith("Relocation section "):
                    in_text = line.split("'")[1] == ".rela.text"
                cols = line.split()
                if in_text and cols and re.fullmatch("[0-9a-f]+",cols[0]):
                    delta = int(cols[0],16) - start
                    if 0 <= delta < 17:
                        prefix.append((delta,cols[2]))
            if prefix != [(9,"R_X86_64_32S")]:
                raise ValueError("unexpected frame relocation")
            idx -= 1
        while idx >= 0 and re.fullmatch(r"(?:mov|lea) .+,%[re]di",ins[idx][1]):
            idx -= 1
        if idx < 0 or not re.fullmatch(r"mov \$0x[0-9a-f]+,%esi",ins[idx][1]):
            raise ValueError("unrecognized ABI argument sequence")
    return int(ins[idx][1].split("$")[1].split(",")[0],16)
