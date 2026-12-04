# Windows ARM64 fork builds

The [Windows ARM64 workflow](../../.github/workflows/fork-windows-arm64.yml) checks upstream stable releases every six hours. You can also run it manually from Actions. It builds the selected upstream revision on a GitHub-hosted Windows ARM64 runner and applies the fork’s compatibility patches. A patch conflict or failed test stops publication.

The workflow uses the stable tag by default. For `v0.2.5` it uses the [official same-version startup repair](https://github.com/Lee-xeo/Claude-Cage/pull/1470) at `155b8b9206f9a1cd4005e23e6df000c1beab4622`, checks that the repair descends from the stable tag, and publishes it under a separate preview tag. Scheduled runs skip previews that are already published. The manual rebuild option revalidates an already published preview without replacing it.

## Install or update

Use the [fork’s ARM64 preview releases](https://github.com/pf-sjtu/Claude-Cage/releases) and verify the installer against `SHA256SUMS`. The [`v0.2.5` repair preview](https://github.com/pf-sjtu/Claude-Cage/releases/tag/arm64-preview-v0.2.5-repair-155b8b92) packages the upstream repair and the Windows guest symlink patch. Unsigned previews are installed manually. An in-app signed update feed requires installers and application executables signed with the same trusted publisher identity.

Before an in-place update, stop the guest and controller with `cage stop` and exit the desktop app. Run the installer from a normal user directory, such as Downloads, and keep the existing installation directory. An in-place ARM64 upgrade to this preview succeeded on Windows 11 build 26200. The [release run](https://github.com/pf-sjtu/Claude-Cage/actions/runs/47274525387) passed installer, rollback, shortcuts, uninstall, and native runtime checks. The hosted runner does not prove WHPX guest boot or end-to-end host mode on an existing guest.

### Windows access denied

Run `icacls.exe` on the **installer file itself** if setup reports `application_file_in_use` after Cage has exited or reports `cannot_create_staging_directory`. An executable carrying a Low Mandatory Level label runs at Low integrity and cannot write to ordinary Medium-integrity program or profile directories. This can also stop a Cage controller extracted from a Low directory before it starts listening. [Windows Mandatory Integrity Control](https://learn.microsoft.com/en-us/windows/win32/secauthz/mandatory-integrity-control)

If the file is Low integrity, download the same release asset directly into a normal user directory or create a new file there from the verified installer bytes. A move within the same volume can retain the Low label. Check the new file with `icacls.exe`, verify its SHA-256 again, and retry. A byte-identical installer passed on the same machine after being written as a new file in a normal directory. [Upstream issue #488](https://github.com/Lee-xeo/Claude-Cage/issues/488)

## Guest symlinks and host mode

The workflow applies the [guest symlink patch](overlays/windows-guest-symlinks.patch) and tests guest symlinks, rename, ordinary file operations, and protected paths on native Windows ARM64. If the selected source already includes the patch, the workflow tests it directly. On NTFS, links created in a Cage Linux guest use extended attributes to preserve the raw POSIX target across moves. Resolve these links from the guest. Windows Explorer sees the underlying file entry.

The `v0.2.5` workflow also runs the host-mode switching, tool relay, and guest software startup regression tests. In `v0.2.5`, host mode gives priority to host tools for host commands and keeps guest Bash available. [Upstream `v0.2.5` release notes](https://github.com/Lee-xeo/Claude-Cage/releases/tag/v0.2.5)
