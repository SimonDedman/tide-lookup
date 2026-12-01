#!/usr/bin/env python
"""Download FES2022b ocean_tide_extrapolated from AVISO via pyTMD.

Credentials are read from ~/.netrc (never passed on the command line or logged):

    machine ftp-access.aviso.altimetry.fr
        login    YOUR_AVISO_USERNAME
        password YOUR_AVISO_PASSWORD

    chmod 600 ~/.netrc

Usage:
    python tide_fes2022_download.py verify     # login + list remote files, no download
    python tide_fes2022_download.py download   # full download (run in background overnight)
"""
import os
import sys
import netrc
import ftplib
from pathlib import Path

HOST = "ftp-access.aviso.altimetry.fr"
REMOTE = "/auxiliary/tide_model/fes2022b/ocean_tide_extrapolated"
# Root data dir (grids land in DEST/fes2022b/...); same env var tide_predict.R reads.
DEST = Path(os.environ.get("TIDE_DATA_DIR", "~/tide-data")).expanduser()


def creds():
    auth = netrc.netrc().authenticators(HOST)
    if not auth:
        sys.exit(f"No ~/.netrc entry for machine {HOST}")
    user, _, password = auth
    return user, password


def verify():
    user, password = creds()
    f = ftplib.FTP(HOST, timeout=60)
    f.login(user, password)
    f.cwd(REMOTE)
    files = []
    f.retrlines("LIST", files.append)
    sizes = []
    names = []
    for ln in files:
        parts = ln.split()
        if len(parts) >= 9:
            try:
                sizes.append(int(parts[4]))
            except ValueError:
                pass
            names.append(parts[-1])
    f.quit()
    total_gb = sum(sizes) / 1e9
    print(f"LOGIN OK as {user}")
    print(f"remote dir: {REMOTE}")
    print(f"files: {len(names)}  total ~ {total_gb:.1f} GB")
    print("sample:", ", ".join(names[:6]))


def download():
    from pyTMD.datasets import fetch_aviso_fes
    user, password = creds()
    DEST.mkdir(parents=True, exist_ok=True)
    print(f"Downloading FES2022 ocean_tide_extrapolated -> {DEST}")
    fetch_aviso_fes(
        model="FES2022",
        directory=str(DEST),
        user=user,
        password=password,
        extrapolated=True,
        timeout=120,
    )
    print("DONE")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "verify"
    {"verify": verify, "download": download}.get(mode, verify)()
