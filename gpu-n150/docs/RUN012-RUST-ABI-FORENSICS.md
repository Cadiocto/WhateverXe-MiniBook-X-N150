# RUN012 Rust ABI forensic report

Date: 2026-12-21  
Repository: Cadiocto/WhateverXe-MiniBook-X-N150  
Branch parent inspected: 7c105285ea1e6939d083ee3bbc6ebaa0ef37ea88  
Pinned dependency: isoriano1968/illumos-drm @ f65a9df3079f57a8479cd1d966bcd400e5def710  
Pinned dependency tree: 5b76c9ffaa7515e765dc6e778c56b5c35d144f21  
Disposition: SOURCE-LEVEL FACADE MATCH; OBJECT-LEVEL AND RUNTIME ABI BLOCKED

## 1. Why the old zero-site result is not a no-caller result

The existing C replay inventory has 101 C compilation units and only one current drm_core unit: drm_facade_ctf.c / drm_facade_ctf.o. Original K02 consumers.json is 7,418,537 bytes, SHA-256 d2b204ad006bc60ab06473cff2df946141490da4070756839f19854223dedf75. Its sole drm_core CTF-shadow record has 187 symbols, 202 declaration occurrences, 0 code sites and 0 undefined symbols. The pinned CTF-shadow source (blob 047a1b1ad8b6cc09c75098848c155bd9e4ac4bcf) states that drm_core is otherwise Rust and that this C source defines no code or data the module uses. The C-only relocation parser has no Rust object ingestion path.

Zero current C replay sites therefore reflects a source/method coverage gap. The historical baseline's 94 distinct names / 2,613 sites are not current Rust-source mapping.

## 2. Source/build identities

| Source | Git blob |
|---|---|
| usr/src/uts/intel/drm_core/Makefile | 5fcc050b5c6a2664cc677b30a4f12c3a2bbde4dc |
| usr/src/uts/common/io/drm/drm_core/Cargo.toml | 4805b1379244ed9128cfae6cd996fafb3e126f0d |
| Workspace Cargo.toml | 231831196a9c24e0e44c0a7973ea7674623c503f |
| Workspace Cargo.lock | d1257e04d703972114664d6b0f415fa69c755423 |
| drm_core/src/lib.rs | e64de2e2ea37ce65b670b357f9bdd8d9a65e53b8 |
| drm_core/src/ffi/mod.rs | 7d8e407bf797a1c075bdb5c08bc0b8e6ca0b506b |
| drm-facade-sys/src/bindings.rs | 4512acb63da88b7f0a2f3deb5899946fe9ef9161 |
| usr/src/Makefile.master | 9fbd541c7e3916e580caef6a38acdd5eac91fc59 |
| kmod target JSON | 67c472e107f4ae77779324d81fe8dea60390b94c |
| Rust link script | 3297a441189a0cd577899a0c0c215037c8012061 |
| core export mapfile | a23253bb01bdb8269077ddf1f81290e5c25e3fdc |
| facade driver import map | 46ee5e654fef1b4aa958433fd57fdad9ca6fc863 |
| C facade header | 1cf924fbfa636e35e82841e64b07dba4ff96c951 |
| facade generator | 5249df2fb53cdbf1f52084b922726266af3eb130 |
| CTF shadow | 047a1b1ad8b6cc09c75098848c155bd9e4ac4bcf |

The drm-module crate is a staticlib. Its Makefile expects target/x86_64-illumos-kmod/release/drm_module.a, then links the archive with drm_facade_ctf.o. The pinned kernel target is x86_64-none-none, 64-bit, static relocation, softfloat, SSE/AVX disabled, panic abort. Makefile.master selects nightly-2026-04-16, -Zbuild-std=core,alloc and compiler-builtins-mem. xtask sets -C symbol-mangling-version=v0 -C force-frame-pointers=yes. The link helper uses ld -ztype=kmod -B reduce -M drm_core.mapfile -z allextract. The mapfile preserves _init, _fini, _info and facade names as global while localizing all other names.

These are intended build rules, not proof of an extant archive or proof that these flags were used in a retained output.

## 3. Source-level FFI declaration/definition comparison

The pinned bindings.rs declares 142 C ABI functions + 1 static = 143 unique facade symbols. Rust #[unsafe(no_mangle)] definitions across 13 drm_core/src/ffi/*.rs units are 134 (133 functions + static drm_debug); src/table.rs adds nine C ABI entry definitions. Exact fetched source blobs were compared by name:

| Measure | Result |
|---|---:|
| C facade declarations | 143 |
| Rust no_mangle definitions | 143 |
| Missing definition names | 0 |
| Extra definition names | 0 |
| Duplicate definitions | 0 |
| Exact name-set match | PASS |

This is source inventory only. It does not show compiler emission, linker resolution, symbol binding/visibility in a real ELF, relocations, function reachability, codegen or calling convention at the machine instruction boundary. _init, _fini and _info are separate module entrypoints and excluded from the facade set.

The facade header's drm_facade_check compares major/minor and public structure sizes against the provider, but this source audit did not compile or execute that check.

## 4. Search for immutable Rust object outputs

GitHub Actions metadata search enumerated 492 artifact records (92 names beginning gpu-). This did not reveal a specifically named Rust archive/object/module/link-map artifact. Metadata search is not proof about all artifact contents.

| Artifact | ID | Size | SHA-256 | Checks |
|---|---:|---:|---|---|
| R12 K02 | 17350637484 | 3,129,012 | 3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c | CRC; 549/549 internal |
| R12 J02 | 17354691728 | 937,967 | 4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce | CRC; 145/145 internal |
| R11 N01 evidence | 17325165658 | 138,175,971 | 7c8b6b77927fd2679f6250b2a149371b2cfee9f9145c86cae4898c381bd5c307 | CRC; 142/142 internal |
| R11 N02 evidence | 17327089589 | 1,237,096 | 5419461e1cde8ee5e40f70ca8c5f6a754c36eaf21e05bdd4284a28c26b780904 | CRC; 166/166 internal |
| R11 N02 outputs | 17328195734 | 137,032,585 | db1ac42a15f11d1dcb644b66ced6d1ce1a487cad757df78e228c5305b2cacb3c | CRC; 4/4 internal |

K02/J02 inventories did not contain .o, .a, .rlib, .rmeta or a final drm_core module. R11 N01/N02 evidence packages likewise did not provide a Rust archive. Their embedded userland tar archives contain shared libraries (.so) for Xorg/Mesa/DDX, not the kernel Rust staticlib. No source-bound drm_module.a, final drm_core ELF, relocation report, link map, nm/elfdump report or DWARF/source map was recovered.

No archive was fabricated and no build was started to generate one.

## 5. Exact evidence required to close the gate

The required missing input is the original target/x86_64-illumos-kmod/release/drm_module.a bound to exact source commit and build metadata (nightly/toolchain, target JSON, profile, features, environment, dep-info and source hashes). Prefer also the final drm_core ELF, link argv/log, export map, member inventory, nm/elfdump symbol and relocation records, and DWARF/source-unit mapping.

When a real archive becomes available, object-only inspection must report archive/member identities, ELF class/machine/endianness, defined/undefined names, versions/binding/visibility, relevant relocations, function/section ownership, source-unit mapping, C facade/provider signature match, indirect callbacks and unresolved gaps. Do not infer this from Rust text.

Current disposition:
- abi_review=REQUIRED
- runtime_abi=UNVERIFIED
- private_type_layout=UNVERIFIED
- object_relocation_coverage=BLOCKED
- final_link_identity=UNVERIFIED
- loaded_kernel/provider_identity=NOT PROVED

No Rust/kernel/module build, install/load, runtime test or hardware test was authorized or performed under this order.
