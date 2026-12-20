"""Set this checkout's local data folder in the existing PBIP parameter."""
from pathlib import Path
import argparse
import re

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / 'powerbi/BudgetVsActual.SemanticModel/definition/expressions.tmdl'


def configure(model, folder, check=False):
    folder = folder.resolve()
    required = ['raw/sales.csv', 'raw/store.csv', 'raw/product.csv',
                'processed/budget.csv', 'processed/category.csv', 'assumptions/geography.csv']
    missing = [f for f in required if not (folder / f).is_file()]
    if missing:
        raise ValueError("Follow docs/BUILD_GUIDE.md first. Missing " + ', '.join(missing))
    path = str(folder).replace('/', '\\').rstrip('\\') + '\\'
    if any(c in path for c in ['"', '\n', '\r', '#(']):
        raise ValueError("Choose a folder without quotes, line breaks or Power Query escapes.")
    original = model.read_bytes()
    text = original.decode('utf-8')
    updated, n = re.subn(r'(?m)^(expression DataFolder = )"[^"\r\n]*"',
                          lambda m: m[1] + '"' + path + '"', text)
    if n != 1:
        raise ValueError("Expected exactly one DataFolder parameter.")
    if not check and text != updated:
        tmp = model.with_suffix('.tmp')
        with tmp.open('xb') as fh:
            fh.write(updated.encode('utf-8'))
        tmp.replace(model)
    return path


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', type=Path, default=ROOT / 'data')
    parser.add_argument('--check', action='store_true', help='Validate without rewriting the model')
    args = parser.parse_args()
    try:
        print("Data folder", configure(MODEL, args.folder, args.check))
    except (OSError, ValueError) as e:
        parser.error(str(e))
