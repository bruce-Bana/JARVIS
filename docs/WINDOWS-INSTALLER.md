# Windows installer

The Windows x64 installer is built by GitHub Actions on a Windows runner.

## Build it
- Run the **JARVIS Windows Installer** workflow from the Actions tab, or push a version tag such as `v1.0.0`.
- The workflow compiles and tests the Python source, packages the orb and dashboard/CLI with PyInstaller, and compiles `installer/JARVIS.iss` with Inno Setup.
- Manual workflow runs publish a downloadable Actions artifact. Version tags additionally attach the installer to a GitHub Release.

## Install
Run `JARVIS-Setup-x64.exe`. The installer is per-user by default and creates Start Menu shortcuts for the orb, dashboard and CLI. Python is not required on the target PC.

## Notes
- The installer is x64 only and targets Windows 10/11.
- JARVIS stores its SQLite data under the user's profile. API credentials must never be embedded in the installer or committed to Git.
- SmartScreen may show an unknown-publisher warning until the executable is code-signed. This build is not signed.
- A successful CI run is not the same as testing the installer on every Windows PC; verify it on a clean Windows 10/11 x64 machine.
