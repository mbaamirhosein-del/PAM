import os
import zipfile

ROOT = '/workspace'
ZIP_PATH = os.path.join(ROOT, 'FlocAnalyzer.zip')

EXCLUDE_DIRS = {'.git', '.venv', '__pycache__', 'data/outputs', 'dist', 'build'}
EXCLUDE_EXTS = {'.mp4', '.zip', '.pyc', '.pyo'}
EXCLUDE_FILES = {'FlocAnalyzer.zip'}


def should_exclude(path: str) -> bool:
    rel = os.path.relpath(path, ROOT)
    parts = rel.split(os.sep)
    for i in range(1, len(parts) + 1):
        p = os.sep.join(parts[:i])
        if p in EXCLUDE_DIRS:
            return True
    base = os.path.basename(path)
    if base in EXCLUDE_FILES:
        return True
    _, ext = os.path.splitext(base)
    if ext.lower() in EXCLUDE_EXTS:
        return True
    return False


def main() -> None:
    if os.path.exists(ZIP_PATH):
        os.remove(ZIP_PATH)
    with zipfile.ZipFile(ZIP_PATH, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(ROOT):
            # Prune excluded dirs
            pruned = []
            for d in list(dirs):
                dpath = os.path.join(root, d)
                rel = os.path.relpath(dpath, ROOT)
                if rel in EXCLUDE_DIRS:
                    pruned.append(d)
            for d in pruned:
                dirs.remove(d)

            for fname in files:
                fpath = os.path.join(root, fname)
                if should_exclude(fpath):
                    continue
                arcname = os.path.relpath(fpath, ROOT)
                zf.write(fpath, arcname)
    print(f'Wrote {ZIP_PATH}')


if __name__ == '__main__':
    main()

