# 07: `tools/fetch` populates `vendor/`

**What to build:** A fresh clone can fill `vendor/` with one command. Everything that can be downloaded from its original host is downloaded and checked against a recorded SHA-256. Items that cannot be fetched automatically (the user's own CP/M-86 disk, the Intel compiler download that needs a browser) are listed with exactly what to obtain and where to put it, and the script says which are missing.

**Blocked by:** None (can start immediately)

**Status:** done

**Priority:** normal

- [x] On a machine with an empty `vendor/`, the command downloads and verifies everything fetchable and reports what is still missing
- [x] A changed or corrupt download is rejected with a clear message
- [x] The expired-certificate hosts are handled without silently disabling verification of what is downloaded (the SHA-256 check covers it)

## Comments
- Done 2026-11-25: `tools/fetch.py` with the manifest `tools/vendor.json` (13 items: 8 required). Verified by fetching into an empty directory (`MPM_VENDOR`): all downloads and the pinned git clone passed their checks and the manually supplied Intel `.7z` was unpacked to the exact layout the build expects (checked by SHA-256). A tampered file and a missing manual item are reported and make the script exit 1.
- The expired-certificate site (cpm.z80.de) is not used: the same files come from the cpm.retropc.se mirror, so TLS is always verified.
- Not exercised: the rejection of a download whose SHA-256 differs (the code path raises and deletes the partial file).
