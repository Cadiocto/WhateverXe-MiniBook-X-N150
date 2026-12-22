# GPU-RUN012 · полный verify12.py — точный blocker и условия восстановления

> **Уточнение 23.12.2026.** [Проверка исходных архивов и полного checkout](../evidence/run012/expert-baseline-recheck.txt) заменяет прежние статусы ниже. C07 PASS для полного RUN011, включая проверку records11. C08 BLOCKED только в части сквозной квалификации RUN012. Восстановлены входы RUN011, совпали данные consumer, DERIVED и отчёт ABI. C12 PASS для CLI R12-K02/J02 из полного checkout fdf2e00e. C13 FAIL. C15 имеет [сверку исторических экспортов и релокаций](../evidence/run012/adln-elf-baseline.txt), текущие runtime ABI и private layouts UNVERIFIED. [Текущий журнал](../../GPU-STATE.md).

## Историческая запись

Дата: 21.12.2026. Статус: **BLOCKED**. Никаких подменных архивов/manifest/evidence не создавалось.

## Полный RUN011 Team Lead package

Ожидаемый точный owner-provided file:
- Имя: GPU-RUN011-TEAM-LEAD.zip
- Размер: 390537260 bytes
- SHA-256: 6ff8f8bdfe3551fc8a279fbd7b627cd9a05429fa60324be83091051b939fe024

Проверенные источники поиска: current conversation uploads, распакованные RUN012 input packages, доступная Library (по имени и SHA), GitHub Actions artifact inventory (487 artifacts по пяти страницам), current repository tree. Точный файл не найден. Не считать его отсутствующим навсегда — он недоступен в текущем рабочем контексте.

Доступен только compact assignment/review:
- GPU-RUN011-REVIEW-RUN012-RU.zip — 49,538 bytes;
- SHA-256 8fb6c0461f489e8863c589f77b66d4715f5d78c89070cde30907d27c9e42fe93;
- internal manifest 15/15 PASS.
Он не является full baseline package.

## Что удалось восстановить

Из exact accepted RUN011 Git commit:
- Commit a40a4ea9d5807eb0521639d48c67463cc0d875b2
- Tree d75e05beb88b828e806740dee1b4a3fdd888075b
- git archive source snapshot: 448 files, 2,641,920 bytes;
- SHA-256 b89488643dcd3b1939d039dd656963fdf182ed3bda8fda00f8023928f2004a95.
- Required RUN011/RUN010/RUN007 source files, including dsi11.py, tl_checks.py, timing10.py, test_lease10.py, test_vbt.py, integration-sources.json, exist at that commit.

This exact source TAR is useful for source-level replay, but it does not contain the full RUN011 Team Lead ZIP, original Actions archives and outer history evidence required by the verifier.

## Required verify12.py input contract

Source-derived constants and accesses in gpu-n150/run012/git12.py / verify12.py:
1. history/RUN011-manifest.json — original RUN011 file inventory, modes and hashes; used to reconstruct prior tree.
2. changes/from-RUN011.patch — exact reverse delta needed by git12.replay().
3. history/GPU-RUN011-REVIEW-RUN012-RU.zip — compact review package with assignment SHA above, extracted and checked by verifier.
4. Root evidence/ — original RUN011 and RUN010 raw evidence archives, not just gpu-n150/evidence.
5. Root profiles/ and chuwi/ records referenced by verify12.py/the independent review replay, plus related evidence ZIPs and manifests.
6. All retained source files selected by RUN011-manifest.json whose hashes/modes are used to reconstruct the exact previous tree.

The full Team Lead ZIP of 390,537,260 bytes is the named authoritative source of those historical records. The verifier must run from a clean full project root with the original relative layout intact.

## Why the current workspace cannot be used as substitute

- Current Git tree contains GPU implementation and current run evidence, but no root history/evidence/profile/chuwi payload set.
- Resume ZIP contains only current review evidence and a compact nested assignment; it is not the full RUN011 handoff.
- Source-only TAR from Git commit does not include original untracked CI artifacts or owner-provided history package.
- Attempt 1's new RUN011 source TAR (448 files / 2.64 MB) confirms only source recovery, not full verifier readiness.

## Minimum recovery package

Provide the exact file above, or a separately authenticated source bundle that includes every original file and manifest with matching hashes. After receipt:
1. Verify archive byte size and SHA-256 before extraction.
2. Verify ZIP CRC and every internal manifest from its own root.
3. Extract into a clean temporary directory; never overlay the current worktree.
4. Restore the exact root layout, including history/, changes/, evidence/, profiles/, chuwi/.
5. Verify the prior RUN011 manifest and tree identity before applying the reverse patch.
6. Run python3 -B gpu-n150/run012/verify12.py; retain complete stdout/stderr, exit code, environment, SHA of all inputs and reconstructed tree.
7. Only then change C07/C08 status. Do not weaken verifier checks or synthesize missing inputs.



## Update · immutable K02/J02 original evidence restored · 21.12.2026

The optional evidence retrieval failure recorded in earlier attempts has been resolved at the source-download layer. Both original GitHub Actions artifacts were reacquired using their original immutable artifact IDs and independently verified in the local container:

| Stage | Original artifact ID | Exact size | SHA-256 | ZIP CRC | Members |
|---|---:|---:|---|---|---:|
| R12-K02 | 17350637484 | 3129012 | `3be1fb7284760b188ee3285e740b75680afecec3182786904531a4309f10ab7c` | PASS | 550 |
| R12-J02 | 17354691728 | 937967 | `4884e74cd0dd686e6af8b318e463ad847db6095a1d1328d02f84ff874d9a18ce` | PASS | 146 |

These IDs, sizes and digests match the strict artifact contract in `gpu-n150/run012/actions12.py`. No fabricated archive or manifest was created. The evidence-input retrieval blocker for link12 is RESOLVED. The full-checkout `python3 -B gpu-n150/run012/link12.py <K02-evidence-dir> <J02-evidence-dir>` CLI has not yet been executed against a complete exact project-relative checkout, so its status is **NOT YET QUALIFIED**, not PASS. The prior narrow helper replay remains only a narrow helper replay.

This recovery does **not** close the full `verify12.py` blocker. The exact owner package `GPU-RUN011-TEAM-LEAD.zip` (390,537,260 bytes; SHA-256 `6ff8f8bdfe3551fc8a279fbd7b627cd9a05429fa60324be83091051b939fe024`) and its historical root manifest, reverse patch, raw evidence, profiles and chuwi data remain absent. Full verify12 stays **BLOCKED**.


## Attempt 6 status · 21.12.2026

Attempt 6 completed SUCCESS for the regression replay only (run 50748654368 / job 156600232392 / source SHA 683b0eb9713b08fbf36e4bfe12d2a2b1d6df87b6). Its `RUN012-REPLAY-RESULT.json` explicitly reports `verify12-full=BLOCKED`, because the clean project transfer lacks the full RUN011 root history/patch/evidence inputs listed above. The successful 299/299, RUN01175/75 and RUN01226/26 regressions do not reconstruct those authoritative historical records and do not close this blocker. The exact expected full package identity remains 390,537,260 bytes / SHA-256 `6ff8f8bdfe3551fc8a279fbd7b627cd9a05429fa60324be83091051b939fe024`.