# Compatibility status

## Confirmed observations

- North American base title ID: `00040000001B8700`.
- North American update title ID: `0004000E001B8700`.
- European base title ID: `000400000017CA00`.
- European update title ID: `0004000E0017CA00`.
- Original bootstrap IPS: 866 bytes, 58 records.
- Community IPS: 22,008 bytes, 257 records.
- Experimental concatenated IPS: 22,866 bytes, 315 records.
- Crash dump: 996 bytes.
- The experimental combined IPS crashed during the loader process at PC `0x140068D8` (ARM11 core 1, prefetch abort; IFSR debug event).
- Restoring the original bootstrap IPS allowed the game to launch again, including with the community ROMFS present.

## Current support matrix

| Target | Status |
|---|---|
| USA base | Needs exact executable profile and full patch validation in this project |
| USA official update | Not supported yet; the prior merged patch crashed |
| USA community 1.10 | Not supported yet; depends on the correct official 1.9.19 update and its own executable profile |
| EUR base/update | Upstream project documents support for EUR base v0.1.0 and update v9.11.0; not a USA compatibility guarantee |
| Experimental concatenated IPS | Known to crash; diagnostics only |

## Development path

1. `tools/inspect_cia.py` validates CIA structure, ticket/TMD title identity, and identifies USA/EUR base/update title IDs.
2. Its optional `--extract` mode uses the user's local ctrtool to extract the executable temporarily and report SHA-256 fingerprints.
3. Add revision-specific USA signatures only after matching the user's own exact base/update executable.
4. Add Old-3DS patches behind strict signature and range checks. A profile mismatch must stop before output.
5. Add a separate community 1.10 profile after the official USA 1.9.19 update path is proven.
6. Test generated output on Original 3DS hardware.

The tool never uploads or modifies the CIA. No USA patch should be labelled working until the exact profile and device tests pass.
