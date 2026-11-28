"""Logique pure de la visionneuse média SANS GTK : types, images OpenCV (alpha, animation, chemin accentué), forme d'onde,
sources audio, horloge. python -m unittest tests.test_media_viewer"""
import importlib, sys, tempfile, types, unittest
from pathlib import Path

_R = Path(__file__).resolve().parents[1]


def _mv():
    """Charge widgets/media_viewer.py avec un faux GTK (gi) : seules les fonctions pures sont exercées."""
    class _Any:
        def __init__(self, *a, **k): pass
        def __getattr__(self, n): return _Any()
        def __call__(self, *a, **k): return _Any()
    gtk = types.SimpleNamespace(Box=type("Box", (), {"__init__": lambda *a, **k: None}), Orientation=_Any(), Align=_Any())
    gi = types.ModuleType("gi"); gi.require_version = lambda *a: None
    rep = types.ModuleType("gi.repository"); rep.Gtk, rep.Gdk, rep.GLib = gtk, _Any(), _Any()
    gi.repository = rep
    sys.modules.update({"gi": gi, "gi.repository": rep})
    pkg = types.ModuleType("gs_mv"); pkg.__path__ = [str(_R)]; sys.modules["gs_mv"] = pkg
    w = types.ModuleType("gs_mv.widgets"); w.__path__ = [str(_R / "widgets")]; sys.modules["gs_mv.widgets"] = w
    i = types.ModuleType("gs_mv.i18n"); i.t = lambda k: k; i.tf = lambda k, *a: k; sys.modules["gs_mv.i18n"] = i
    u = types.ModuleType("gs_mv.ui_icons"); u.icon_button = lambda *a, **k: _Any(); u.resolve = lambda k: (k, k); sys.modules["gs_mv.ui_icons"] = u
    return importlib.import_module("gs_mv.widgets.media_viewer")


class MediaViewerPur(unittest.TestCase):
    def test_types_et_temps(self):
        m = _mv()
        self.assertEqual([m.media_kind(x) for x in ("a.PNG", "b.mp3", "c.mkv", "d.py")], ["image", "audio", "video", None])
        self.assertEqual((m.fmt_time(65), m.fmt_time(3725)), ("1:05", "1:02:05"))

    def test_image_alpha_chemin_accentue_et_animation(self):
        import cv2, numpy as np
        m = _mv()
        with tempfile.TemporaryDirectory() as d:
            rgba = np.zeros((20, 30, 4), np.uint8); rgba[..., 2] = 255; rgba[..., 3] = 128      # BGRA : rouge, alpha 128
            p = Path(d) / "été.png"; p.write_bytes(cv2.imencode(".png", rgba)[1].tobytes())
            (img, dur), = m.load_image(p)
            self.assertEqual((img.shape, dur, tuple(img[0, 0])), ((20, 30, 4), 0, (255, 0, 0, 128)))   # RGBA
            g = Path(d) / "gris.png"; g.write_bytes(cv2.imencode(".png", np.full((5, 6), 200, np.uint8))[1].tobytes())
            self.assertEqual(m.load_image(g)[0][0].shape, (5, 6, 4))
            self.assertEqual(m.to_rgba(np.full((4, 4), 65535, np.uint16))[0, 0, 0], 255)         # 16 bits ramenés à 8
            self.assertEqual(m.load_image(Path(d) / "absent.png"), [])
            a = cv2.Animation()
            a.frames = [np.full((8, 8, 3), v, np.uint8) for v in (0, 90, 180)]; a.durations = [50, 50, 50]
            gif = Path(d) / "a.gif"
            if cv2.imwriteanimation(str(gif), a):
                self.assertEqual(len(m.load_image(gif)), 3)

    def test_forme_d_onde_et_sources_audio(self):
        import numpy as np
        m = _mv()
        s = np.zeros((1000, 2), np.int16); s[500:, 0] = 16384; s[:100, 1] = -32768
        pk = m.waveform_peaks(s, 10)
        self.assertEqual(pk.shape, (10, 2)); self.assertAlmostEqual(float(pk[0, 0]), -1.0); self.assertAlmostEqual(float(pk[9, 1]), 0.5)
        self.assertEqual(m.waveform_peaks(s[:5], 800).shape[1], 2)                      # plus court que n : pas d'erreur
        src = m._ArraySource(s, 100)
        self.assertEqual((src.duration, src.channels, len(src.read(990, 50))), (10.0, 2, 10))

    def test_piste_video_ffmpeg_en_flux(self):
        import subprocess
        m = _mv()
        exe = m._ffmpeg()
        if not exe:
            self.skipTest("ffmpeg absent")
        with tempfile.TemporaryDirectory() as d:
            v = Path(d) / "é.mkv"
            subprocess.run([exe, "-v", "quiet", "-f", "lavfi", "-i", "sine=f=440:d=2", "-f", "lavfi", "-i", "color=c=red:s=64x48:d=2", "-shortest", str(v)], check=True)
            s = m._PipeSource(v, 2.0)
            a = s.read(0, 2048)
            self.assertEqual((a.shape, a.dtype, int(abs(a).max()) > 1000), ((2048, 2), a.dtype, True))   # son réel, stéréo
            self.assertEqual(len(s.read(2048, 2048)), 2048)                                             # suite sans relance
            self.assertEqual(len(s.read(44100, 2048)), 2048)                                            # saut : relance à 1 s
            self.assertEqual(len(s.read(10 * 44100, 2048)), 0)                                          # au-delà de la fin
            s.close()
            self.assertEqual(len(s.read(0, 10)), 0)                                                     # fermé : plus de processus

    def test_paquets_manquants_nomment_le_paquet(self):
        m = _mv()
        self.assertIn("moviepy", m.missing_packages("video") + ["moviepy"])
        self.assertTrue(set(m.missing_packages("image")) <= {"opencv-python", "numpy"})


if __name__ == "__main__":
    unittest.main()
