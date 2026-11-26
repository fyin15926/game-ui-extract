import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

SCRIPT = Path(__file__).with_name('extract_ui.py')


class ExtractionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'source.png'
        self.out = self.root / 'result'
        arr = np.full((12, 14, 4), (240, 240, 240, 255), dtype=np.uint8)
        arr[3:9, 4:10] = (40, 60, 80, 255)
        arr[5, 6] = (240, 240, 240, 255)  # sealed interior same as background
        arr[6, 7] = (90, 80, 70, 128)
        self.arr = arr
        Image.fromarray(arr).save(self.source)

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), str(self.source),
            '--box', '2', '1', '10', '10', '--out', str(self.out), *args],
            capture_output=True, text=True)

    def test_crop_preserves_pixels_dimensions_and_source(self):
        before = self.source.read_bytes()
        r = self.run_cli('--method', 'crop')
        self.assertEqual(r.returncode, 0, r.stderr)
        result = np.array(Image.open(self.out / 'asset.png'))
        np.testing.assert_array_equal(result, self.arr[1:11, 2:12])
        self.assertEqual(self.source.read_bytes(), before)
        info = json.loads((self.out / 'manifest.json').read_text())
        self.assertEqual(info['box_xywh'], [2, 1, 10, 10])
        self.assertEqual(info['source_size'], [14, 12])
        self.assertEqual(info['rgb_changed_pixels'], 0)
        with Image.open(self.out / 'position-overlay.png') as overlay:
            self.assertEqual(overlay.size, (14, 12))
            self.assertEqual(overlay.getpixel((7, 6)), (90, 80, 70, 128))

    def test_colorkey_retains_sealed_interior_and_existing_alpha(self):
        r = self.run_cli('--method', 'colorkey', '--background', '240', '240', '240')
        self.assertEqual(r.returncode, 0, r.stderr)
        result = np.array(Image.open(self.out / 'asset.png'))
        np.testing.assert_array_equal(result[:, :, :3], self.arr[1:11, 2:12, :3])
        self.assertEqual(result[0, 0, 3], 0)
        self.assertEqual(result[4, 4, 3], 255)
        self.assertEqual(result[5, 5, 3], 128)

    def test_mask_multiplies_alpha_without_recoloring(self):
        mask = self.root / 'mask.png'
        Image.new('L', (10, 10), 128).save(mask)
        r = self.run_cli('--method', 'mask', '--mask', str(mask))
        self.assertEqual(r.returncode, 0, r.stderr)
        result = np.array(Image.open(self.out / 'asset.png'))
        np.testing.assert_array_equal(result[:, :, :3], self.arr[1:11, 2:12, :3])
        self.assertEqual(result[5, 5, 3], 64)

    def test_rejects_wrong_mask_size_without_outputs(self):
        mask = self.root / 'mask.png'
        Image.new('L', (5, 5), 255).save(mask)
        r = self.run_cli('--method', 'mask', '--mask', str(mask))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('mask size', r.stderr)
        self.assertFalse(self.out.exists())

    def test_rejects_empty_mask_without_outputs(self):
        mask = self.root / 'mask.png'
        Image.new('L', (10, 10), 0).save(mask)
        r = self.run_cli('--method', 'mask', '--mask', str(mask))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('empty foreground', r.stderr)
        self.assertFalse(self.out.exists())

    def test_rejects_ambiguous_color_mask(self):
        mask = self.root / 'mask.png'
        Image.new('RGB', (10, 10), 'white').save(mask)
        r = self.run_cli('--method', 'mask', '--mask', str(mask))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('grayscale', r.stderr)
        self.assertFalse(self.out.exists())

    def test_rejects_out_of_bounds_and_existing_directory(self):
        r = self.run_cli('--method', 'crop', '--box', '13', '0', '5', '5')
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse(self.out.exists())
        self.out.mkdir()
        sentinel = self.out / 'asset.png'
        sentinel.write_bytes(b'user file')
        r = self.run_cli('--method', 'crop')
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(sentinel.read_bytes(), b'user file')


if __name__ == '__main__':
    unittest.main()
