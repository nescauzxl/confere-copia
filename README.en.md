# ConfereCópia

[Português](README.md) · English

Did every photo make it onto your backup drive? ConfereCópia compares two folders and their subfolders, then lists the path of each difference. When two files have the same size, it compares their SHA-256 hashes to check whether their contents match.

ConfereCópia runs offline with Python 3.9 or later. It uses only the Python standard library and opens files read-only.

## Verify a copy

Choose **Code → Download ZIP** on GitHub, extract the archive, and open a terminal in the folder containing `confere_copia.py`. Pass the original folder first and the backup folder second. For example, if the backup is in `E:\Backup\Photos`, use that full path as the second argument.

**Windows (PowerShell)**

```powershell
py -3 confere_copia.py --lang en "C:\Family Photos" "E:\Backup\Family Photos"
```

**Linux or macOS**

```sh
python3 confere_copia.py --lang en "$HOME/Photos" "/Volumes/Backup/Photos"
```

Replace the example paths with your own. Use `--lang en` for English messages or omit it for Portuguese. To see all options, run `python confere_copia.py --lang en --help`.

For example, if one photo is missing and another changed without changing size, the report might say:

```text
MISSING  "2024/beach.jpg"  (missing from the copy)
DIFFERENT  "2025/party.jpg"  (file contents differ)
Differences found. Identical files: 38.
```

A **missing** item exists only in the original folder. An **extra** item exists only in the copy. The report also flags missing or extra empty folders and paths that are files on one side and directories on the other.

## Use in scripts

Add `--json` for a machine-readable report. Both languages use the same JSON output so scripts can rely on these fields:

| Field | Meaning |
| --- | --- |
| `codigo` | Exit code, also returned to the shell |
| `arquivos_identicos` | Number of files verified as identical |
| `ocorrencias` | List of differences and errors |
| `estado`, `caminho`, `detalhe` | Status, relative path, and description for each entry |

The status values are `ausente` (missing), `extra` (extra), `diferente` (different contents or size), `tipo` (type mismatch), and `erro` (error).

| Exit code | Meaning |
| --- | --- |
| `0` | The folder trees match. |
| `1` | Verification finished and found differences. |
| `2` | Verification was incomplete. Review the errors before relying on the copy. |

## What gets checked

- Relative paths must match exactly, including case and accents. ConfereCópia reads file contents in 1 MiB blocks. The comparison excludes permissions, timestamps, alternate data streams, and other metadata.
- Choose two separate folders, neither inside the other. Keep the files unchanged until verification finishes. A scan of a changing folder cannot give a point-in-time snapshot.
- Symbolic links, Windows junctions, other reparse points, and special files produce exit code `2`. If either folder cannot be fully inventoried, verification stops before classifying paths. For cloud files, use a regular local copy.

## Contribute

To report a problem, open an issue with your Python version, operating system, exit code, and a small example using fictional filenames. For a fix, include a test that reproduces the problem and run the suite from the project root:

```sh
python -m unittest discover -s tests -v
```

The tests use temporary folders. The GitHub Actions workflow is configured for Windows, Linux, and macOS. You can reuse and adapt the code under the [MIT license](LICENSE).
