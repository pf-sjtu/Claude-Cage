# Windows ARM64 fork builds

The Windows ARM64 build workflow checks upstream stable releases daily. Run it manually from Actions to retry. It builds the exact upstream tag on a GitHub-hosted Windows ARM64 runner and applies the compatibility overlay. A missing patch anchor or failed test stops publication. Published upstream versions are skipped on scheduled runs.

A successful run publishes an unsigned ARM64 preview with corresponding sources and SHA-256 checksums. The installer and workbench are tested on the runner. WHPX is required for running a local guest and nested virtualization is outside the runner's supported guarantees.

The fork builds only look for a newer Windows ARM64 installer from this repository. Unsigned previews use manual installation and cannot switch to upstream via the in-app updater. A signed update feed requires installers and application executables signed with the same trusted publisher identity.
