"""Pixel regression for the static star field and the moving northern lights."""
import unittest
from pathlib import Path

import numpy as np
from PySide6.QtGui import QImage

from aurora_layer import AuroraLayer, _SKY


def pixels(image):
    return np.frombuffer(image.constBits(), np.uint8).reshape(
        image.height(), image.width(), 4)[:, :, :3].copy()


def isolated_stars(sky):
    # Test points are peaks in the original picture, independent of the renderer.
    gray = sky.mean(axis=2)
    y, x = np.where(gray[4:-4, 4:-4] > 80)
    y, x = y+4, x+4
    center = gray[y, x]
    isolated = np.ones_like(x, dtype=bool)
    for dx, dy in ((1,0), (0,1), (1,1), (1,-1)):
        for sign in (-1,1):
            isolated &= center - gray[y+dy*sign, x+dx*sign] > 5
            isolated &= center - gray[y+dy*3*sign, x+dx*3*sign] > 27
    return y[isolated], x[isolated]


class AuroraTest(unittest.TestCase):
    def test_star_peaks_and_foreground(self):
        assets = Path(__file__).resolve().parent / "theme_assets"
        for theme in _SKY:
            with self.subTest(scene=theme):
                src = QImage(str(assets / (theme+".png"))).convertToFormat(QImage.Format.Format_RGB32)
                self.assertFalse(src.isNull())
                original = pixels(src)
                renderer = AuroraLayer(src, theme)
                y, x = isolated_stars(original[:int(src.height()*.35)])
                self.assertGreater(len(x), 15)
                ground = round(src.height()*.67)
                for t, bands in ((.3, (0,)*4), (3.8, (.65,.7,.6,.2)), (8.7, (1,)*4)):
                    frame = pixels(renderer.render(t, 1., bands))
                    self.assertTrue(np.array_equal(frame[ground:], original[ground:]))
                    peaks = frame[y, x].mean(axis=-1)
                    moved = np.zeros(len(x), dtype=bool)
                    for dy in (-1,0,1):
                        for dx in (-1,0,1):
                            moved |= frame[y+dy,x+dx].mean(axis=-1) > peaks
                    print(theme, t, len(x), 'star peaks, displaced', moved.sum())
                    self.assertEqual(moved.sum(), 0)
                self.assertTrue(np.array_equal(pixels(src), original))
                a = pixels(renderer.render(0., 1., (0,)*4))
                b = pixels(renderer.render(2., 1., (0,)*4))
                self.assertGreater(np.mean(np.abs(a.astype(float)-b)), .5)


if __name__ == "__main__":
    unittest.main()

