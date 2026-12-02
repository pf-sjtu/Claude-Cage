# Windows ARM64 build

Run **Windows ARM64 build** in Actions. It resolves the latest stable upstream release and verifies the tag's commit after checkout. All builds run on GitHub-hosted Windows ARM64.

The current workflow checks the standalone Windows client and native QEMU independently. Artifacts are development builds. The client connects to an existing Cage server. The full Windows installer and the fork's signed update channel are separate milestones.
