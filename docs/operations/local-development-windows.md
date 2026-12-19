# Windows setup without administrator rights

This guide records the custodian's Windows installation, last checked on 2026-11-20. Use it if you cannot install a PostgreSQL service. If Python, uv and a supported PostgreSQL server already work on your machine, start with the [local development guide](local-development.md) instead.

## Tools

| Tool | Recorded version | Location or installation method |
| --- | --- | --- |
| Python | 3.12 | Existing system installation, found by uv. |
| uv | 0.13.9 | Installed with `winget install --id astral-sh.uv --exact --scope user` under `%LOCALAPPDATA%\Microsoft\WinGet\Packages\astral-sh.uv_*`. Hard links for `uv.exe`, `uvx.exe` and `uvw.exe` live in `%USERPROFILE%\bin`, which is on `PATH`. |
| PostgreSQL | 18.7 | EnterpriseDB binaries extracted under `%LOCALAPPDATA%\PostgreSQL\18.7-2\pgsql`. |
| PostgreSQL data | Cluster of PostgreSQL 18 | `%LOCALAPPDATA%\PostgreSQL\data-18`. |

## Install and start PostgreSQL

The recorded Windows installer (`PostgreSQL.PostgreSQL.18` in winget) installs a service and requires administrator rights. The EnterpriseDB binaries archive can run as the current user instead:

1. Download the Windows x64 binaries archive from the [EnterpriseDB download site](https://get.enterprisedb.com/postgresql/). The recorded archive was `postgresql-18.7-2-windows-x64-binaries.zip`, extracted to `%LOCALAPPDATA%\PostgreSQL\18.7-2`.
2. Check that `postgres.exe`, `initdb.exe`, `pg_ctl.exe` and `psql.exe` carry a valid Authenticode signature from EnterpriseDB Corporation. The recorded archive had no published checksum to compare against.
3. Hard-link the executables and DLLs from `pgsql\bin` into `%USERPROFILE%\bin`. Because PostgreSQL resolves `share` and `lib` relative to the hard-linked executable, create directory junctions at `%USERPROFILE%\share` and `%USERPROFILE%\lib` pointing to `pgsql\share` and `pgsql\lib`. In PowerShell, use `New-Item -ItemType Junction`. The `lib` junction is needed for the `dict_snowball` text search dictionaries.
4. If you do not already have a cluster, choose a password for the local PostgreSQL administrator, put it in a temporary password file, and initialize the cluster with `initdb -D "<data directory>" -U postgres -A scram-sha-256 -E UTF8 --no-locale --pwfile="<password file>"`. Remove the password file afterward. This administrator is separate from the application's database role.
5. Start the server with `pg_ctl -D "<data directory>" -l "<log file>" start`. The recorded setup listens on loopback only. It is not a Windows service, so start it again after logging back in as needed.

Return to [Create the local database](local-development.md#create-the-local-database) for the application role, database and shared project commands. For a cluster initialized above, connect as the administrator with `psql -h 127.0.0.1 -U postgres -d postgres`.
