import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from configure_data import configure


class DataFolderTests(unittest.TestCase):
    def test_missing_data_then_repeatable_install(self):
        with TemporaryDirectory() as name:
            root = Path(name)
            file = root / 'expressions.tmdl'
            original = b'expression DataFolder = "old" meta [IsParameterQuery=true]\r\n'
            file.write_bytes(original)
            with self.assertRaises(ValueError):
                configure(file, root)
            self.assertEqual(file.read_bytes(), original)
            for entry in ['raw/sales.csv','raw/store.csv','raw/product.csv','processed/budget.csv',
                          'processed/category.csv','assumptions/geography.csv']:
                path = root / entry
                path.parent.mkdir(exist_ok=True)
                path.touch()
            expected = configure(file, root, True)
            self.assertEqual(file.read_bytes(), original)
            for _ in range(2):
                configure(file, root)
                self.assertEqual(file.read_bytes(), original.replace(b'"old"',b'"'+expected.encode()+b'"'))
