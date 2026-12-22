# Troubleshooting on Windows: MediaPipe is blocked

## The error

```
OSError: [WinError 4551] An Application Control policy has blocked this file
```

It appears when the app starts, or when the tests import MediaPipe. Windows is refusing to load one of MediaPipe's compiled DLL files inside the virtual environment. Smart App Control and Windows Defender Application Control (WDAC) are the usual sources of this message. Which one applies on a given computer has not been confirmed for this project.

Nothing in this project's code causes it, and the tests that do not load MediaPipe run normally. Work through the options in this order: the first ones change nothing about your security settings.

## Option 1: Run the app in WSL (recommended)

WSL runs a Linux copy of Python, so Windows' DLL policy does not apply.

1. In PowerShell as Administrator: `wsl --install`, then restart.
2. In the WSL terminal:
   ```bash
   sudo apt update
   sudo apt install python3-venv python3-pip -y
   ```
3. Go to the project (adjust the path to where you cloned it):
   ```bash
   cd /mnt/c/Users/<your-windows-name>/craniofacial-3d-analyzer
   ```
4. Make a separate environment. The Windows `backend\venv` does not work inside WSL:
   ```bash
   python3 -m venv backend/venv-wsl
   source backend/venv-wsl/bin/activate
   pip install -r requirements.txt
   ```
5. Start the server and open http://localhost:8000 in your Windows browser:
   ```bash
   python -m uvicorn backend.app.main:app --host 0.0.0.0
   ```
   `--host 0.0.0.0` lets the Windows browser reach the server in WSL. Keep the WSL terminal open while you use the app.

Do not commit `backend/venv-wsl`.

## Option 2: Find out which policy blocked the file

Open Event Viewer, then Applications and Services Logs, Microsoft, Windows, CodeIntegrity, Operational. An entry for the blocked MediaPipe file names the policy that refused it. Knowing this tells you whether Smart App Control or a WDAC policy is the cause.

## Option 3: Try a different MediaPipe version

```powershell
.\backend\venv\Scripts\pip.exe uninstall mediapipe -y
.\backend\venv\Scripts\pip.exe install mediapipe==0.10.9
```

This project has not been tested with that version, so run the tests afterwards. A different version contains different DLL files, so it may or may not be blocked.

## Option 4: Defender exclusion (may not help)

```powershell
Add-MpPreference -ExclusionPath "<full path to your backend\venv folder>"
```

Run it in an Administrator PowerShell. A Defender exclusion does not override an Application Control policy, so this may have no effect.

## Option 5: Turn off Smart App Control (last resort)

Settings, Privacy and security, Windows Security, App and browser control, Smart App Control, Off.

**Warning:** this lowers your computer's protection against unknown programs, and Windows does not let you switch it back on without resetting the PC. Use WSL instead unless you understand and accept this.
