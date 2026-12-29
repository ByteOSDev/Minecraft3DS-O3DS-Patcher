# Compatibility status

## Confirmed observations

- North American base title ID: `00040000001B8700`.
- North American update title ID: `0004000E001B8700`.
- European base title ID: `000400000017CA00`.
- European update title ID: `0004000E0017CA00`.
- The first USA preflight extracted both executables and reported valid IVFC levels.
- USA base `code.bin` SHA-256: `a4e5972ee52adfc316606f6edba7d19228eba0fe9e828d9584acc752c876650b`.
- USA update `code.bin` SHA-256: `7e58f876a531428b484a4a71bdca364413ce86c6bb63250ca375605e41f260f0`.
- Original bootstrap IPS: 866 bytes, 58 records.
- Community IPS: 22,008 bytes, 257 records.
- Experimental concatenated IPS: 22,866 bytes, 315 records.
- The experimental combined IPS crashed during the loader process at PC `0x140068D8`.
- Restoring the original bootstrap IPS allowed the game to launch again, including with the community ROMFS present.

## Separate Old 3DS Edition identity

The intended output is a second HOME Menu application named **Minecraft: Old 3DS Edition**, not a Luma patch layered over the retail New Nintendo 3DS title.

- Dedicated project title ID: `000400000F4D434F`.
- Dedicated output: `build/old-3ds-edition/Minecraft-Old-3DS-Edition.cia`.
- Dedicated Luma title directory: `luma/titles/000400000F4D434F/`.
- The retail USA base/update IDs remain input identities only; the output must never be installed under `00040000001B8700`.
- Before installation, the builder must check that the dedicated ID is not already installed on the console.

Changing only the CIA TMD or ticket is insufficient. A real standalone CIA builder must consistently rewrite and validate the relevant NCCH Program ID, ExHeader identity, TMD title ID, ticket title ID, and any associated metadata, while preserving valid content hashes/signatures as required by the format. The output must then be inspected again before being offered for installation.

`install_target.py` currently defines and tests the isolated identity/output layout. It does **not** yet rewrite CIA metadata or produce a CIA.

## Current support matrix

| Target | Status |
|---|---|
| USA base | Fingerprinted; exact Old-3DS executable profile and patch validation still required |
| USA official update | Fingerprinted; exact profile and compatibility patch not implemented |
| USA community 1.10 | Not supported yet; depends on the official USA update path |
| Separate title packaging | Identity and output layout defined; CIA metadata re-identification not implemented |
| EUR base/update | Upstream project documents EUR support; not a USA compatibility guarantee |
| Experimental concatenated IPS | Known to crash; diagnostics only |

## Development path

1. Validate the exact USA base/update fingerprints from the first-run reports.
2. Develop and test revision-specific Old-3DS compatibility changes; stop on any unknown fingerprint.
3. Build a separate CIA under the dedicated Old 3DS Edition title ID, consistently updating all required identities and metadata.
4. Verify the built CIA's title ID, content structure, and hashes before installation.
5. Test installation and launch on Original 3DS hardware without touching the retail title's Luma directory.
6. Add the community 1.10 profile only after the official USA 1.9.19 path is proven.

No installable USA CIA should be generated until the exact profile and packaging checks pass.
