# RUN012 C08 derived input and replay identity

> **Уточнение 23.12.2026.** [Проверка исходных архивов и полного checkout](../evidence/run012/expert-baseline-recheck.txt) заменяет прежние статусы ниже. C07 PASS для полного RUN011, включая проверку records11. C08 BLOCKED только в части сквозной квалификации RUN012. Восстановлены входы RUN011, совпали данные consumer, DERIVED и отчёт ABI. C12 PASS для CLI R12-K02/J02 из полного checkout fdf2e00e. C13 FAIL. C15 имеет [сверку исторических экспортов и релокаций](../evidence/run012/adln-elf-baseline.txt), текущие runtime ABI и private layouts UNVERIFIED. [Текущий журнал](../../GPU-STATE.md).

## Историческая запись

**Reviewed branch HEAD:** `28164127310aff19ce4a006403b82c2bedf2bb59`  
**Correction ZIP SHA-256:** `9d488d31172491105072659b76309fc66e9dc7793fa3e5eeddea474cc7895ad1`  
**ZIP CRC:** PASS.

## DERIVED RUN010 input

`gpu-n150/evidence/run012/RUN010-used.DERIVED.json` is an exact 5,121-byte projection of the sole `R10-K02` row in `gpu-n150/evidence/run010/actions.json`. Its Git blob is `b627a669085728b93baa345850f0cde2945f558a`, matching the uploaded `RUN010-used.DERIVED.json` byte-for-byte. The row identity is run `50477305481`, attempt `1`, job `155751484526`, source `62979af4781ef7416d59694345f3d2d27968e8ae`.

It is DERIVED, not historical original. Provenance is stored separately and explicitly labels the classification. The generator writes the target path supplied with `--out`; in a clean qualification workspace that path must be `history/RUN010-used.json`.

The Team Lead-supplied provenance records the following original-source checks: RUN011 outer ZIP 390,537,260 bytes / SHA-256 `6ff8f8bdfe3551fc8a279fbd7b627cd9a05429fa60324be83091051b939fe024`, 1000 internal hashes; nested RUN010 ZIP 98,170,306 bytes / SHA-256 `e820cefab40ab43511dbc82511cfe24d5d742268c708e4872b65d7b940c038d1`, 698 internal hashes; R10-K02 evidence 17305922164, 8,215,693 bytes / SHA `cd3d78c1e28e93c18b1a0bfea2d2d5993e6e170f35f9bdff66e9e8ace4af8500`, 374 internal hashes; outputs 17305662858, 3,249 bytes / SHA `373157ee99bc9701615ff1037bab8438b357bd35706c7d4b7fc4501fd0b64f8a`, 7 internal hashes. Consumer replay record is 1,239 bytes / SHA `5a9d9d26edf9165bb83b4b16c12d9167d5cdfe9746b0a1f716b793a04a7e2592`.

**Session boundary:** the correction ZIP itself was checked for CRC and extracted. The 390,537,260-byte original RUN011 owner archive and the two original R10-K02 ZIPs were not present in this session's mounted files, so their outer contents were not independently re-run here. The supplied provenance claims are preserved as supplied; no claim of fresh full source revalidation is made.

## R12-REPLAY identity ledger

Six experiments are recorded separately from the five-stage RUN012 Actions inventory. Uniqueness is defined by `(run_id, run_attempt)` and separately by `job_id`. Repeated `run_attempt=1` across distinct run IDs is valid. The five historical failures and regression-only success remain unchanged.

## Acceptance

C08 remains OPEN. This commit adds the DERIVED input, generator and provenance only. It does not create the missing historical original, reconstruct the full 82-patch history, run `verify12.py`, or accept RUN012. Published HOLD remains.
