# Compatibility status

## Confirmed observations

- Target region: North American Minecraft New Nintendo 3DS Edition.
- Title ID: `00040000001B8700`.
- Original bootstrap IPS: 866 bytes, 58 records.
- Community IPS: 22,008 bytes, 257 records.
- Experimental concatenated IPS: 22,866 bytes, 315 records.
- Crash dump: 996 bytes.
- The experimental combined IPS crashed during the loader process at PC `0x140068D8` (ARM11 core 1, prefetch abort; IFSR debug event).
- Restoring the original bootstrap IPS allowed the game to launch again, including with the community ROMFS present.

## Interpretation

Non-overlapping IPS write ranges are not proof of compatibility. Patches can depend on a specific executable layout, code revision, loader behavior, or data changed by another patch. Blindly concatenating records is unsafe.

## Current support matrix

| Target | Status |
|---|---|
| North American base game | Existing upstream bootstrap workflow is the starting point; reproducible local pipeline and device testing still required |
| North American community 1.10 update | Not supported yet; exact update executable signatures and Old-3DS changes must be derived |
| Experimental concatenated IPS | Known to crash; retained for diagnostics only |

## Work required for USA 1.10

1. Identify exact USA base and update executable revisions using local user-supplied dumps.
2. Compare executable layout and relevant code/data regions against supported upstream revisions.
3. Define revision-guarded patch signatures and Old-3DS compatibility changes for the USA update.
4. Integrate community 1.10 changes at source/signature level rather than concatenating opaque IPS records.
5. Generate patches only when all expected signatures match; otherwise stop with a clear unsupported-revision error.
6. Test on an Original 3DS and confirm recovery using unmodified files.

No USA 1.10 patch should be labelled working until those checks and device tests pass.
