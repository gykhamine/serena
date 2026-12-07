"""Voix par diapositive, SANS GTK : import de n'importe quelle extension, piste voix calée sur les diapositives, son du MP4, PowerPoint sans voix.
python -m unittest tests.test_presentation_voix"""
import importlib.util, shutil, subprocess, sys, tempfile, unittest, wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
_s = importlib.util.spec_from_file_location("presentation_core", Path(__file__).resolve().parents[1] / "presentation_core.py")
pc = importlib.util.module_from_spec(_s); sys.modules["presentation_core"] = pc; _s.loader.exec_module(pc)
FF = shutil.which("ffmpeg"); FP = shutil.which("ffprobe")


def _tone(path, seconds, freq=440):
    subprocess.run([FF, "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"sine=frequency={freq}:duration={seconds}", str(path)], check=True)


def _deck(*durations):
    d = pc.new_deck("mobile"); d["fps"] = 5; d["slides"] = []
    for x in durations:
        s = pc.new_slide(); s["duration"] = x; s["transition"] = "none"; d["slides"].append(s)
    return d


def _peak(path, t0, t1):
    with wave.open(str(path)) as w:
        r = w.getframerate(); w.setpos(int(t0 * r)); raw = w.readframes(int((t1 - t0) * r))
    return max((abs(int.from_bytes(raw[i:i + 2], "little", signed=True)) for i in range(0, len(raw), 2)), default=0)


@unittest.skipIf(not FF, "ffmpeg absent")
class Voix(unittest.TestCase):
    def test_import_toute_extension(self):
        with tempfile.TemporaryDirectory() as tmp:
            for ext in ("mp3", "ogg", "flac", "m4a", "wav", "aac", "opus", "weird"):
                src = Path(tmp) / f"a.{ext}"
                try:
                    if ext == "weird":   # extension inconnue : le contenu décide, pas le nom
                        _tone(Path(tmp) / "b.mp3", 1); shutil.copy(Path(tmp) / "b.mp3", src)
                    else:
                        _tone(src, 1)
                except subprocess.CalledProcessError:
                    continue   # encodeur absent de ce FFmpeg
                out, sec = pc.voice_import(src, Path(tmp) / "v")
                self.assertTrue(out.endswith(".wav")); self.assertAlmostEqual(sec, 1.0, delta=0.15, msg=ext)
                with wave.open(out) as w:
                    self.assertEqual((w.getnchannels(), w.getsampwidth(), w.getframerate()), (1, 2, pc.VOICE_RATE))

    def test_fichier_illisible(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "x.mp3"; bad.write_bytes(b"pas du son")
            with self.assertRaises(RuntimeError):
                pc.voice_import(bad, Path(tmp) / "v")
            self.assertEqual(list((Path(tmp) / "v").glob("*.wav")), [])   # pas de fichier orphelin

    def test_enregistrement_reechantillonne(self):
        with tempfile.TemporaryDirectory() as tmp:
            pcm = b"\x00\x10" * 48000   # 1 s à 48 kHz
            out, sec = pc.voice_save_pcm(pcm, 48000, Path(tmp) / "v")
            self.assertAlmostEqual(sec, 1.0, delta=0.05); self.assertEqual([p.name for p in (Path(tmp) / "v").iterdir()], [Path(out).name])

    def test_piste_calee_sur_les_diapositives(self):
        with tempfile.TemporaryDirectory() as tmp:
            _tone(Path(tmp) / "long.wav", 5); v, _ = pc.voice_import(Path(tmp) / "long.wav", tmp)
            d = _deck(2, 3, 2); d["slides"][1]["voice"] = v      # voix de 5 s sur une diapositive de 3 s : coupée à 3 s
            out = Path(tmp) / "piste.wav"; self.assertTrue(pc.voice_track(d, out))
            self.assertAlmostEqual(pc.voice_seconds(out), 7.0, delta=0.01)
            self.assertEqual(_peak(out, 0, 1.9), 0); self.assertGreater(_peak(out, 2.1, 4.9), 1000); self.assertEqual(_peak(out, 5.1, 6.9), 0)

    def test_sans_voix_rien_n_est_ecrit(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = _deck(2); d["slides"][0]["voice"] = str(Path(tmp) / "absent.wav")   # fichier disparu : ignoré
            self.assertFalse(pc.voice_track(d, Path(tmp) / "p.wav")); self.assertFalse((Path(tmp) / "p.wav").exists())

    def test_ancien_fichier_et_pptx_sans_voix(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = Path(tmp) / "a.gspres"; old.write_text('{"slides":[{"duration":2,"elements":[]}]}', encoding="utf-8")
            self.assertEqual(pc.load(old)["slides"][0]["voice"], "")   # .gspres d'avant la voix

    @unittest.skipIf(not FP or pc.missing(pptx=True), "ffprobe / pillow / numpy / python-pptx absent")
    def test_mp4_avec_voix_et_pptx_sans(self):
        with tempfile.TemporaryDirectory() as tmp:
            _tone(Path(tmp) / "m.mp3", 6, 220); _tone(Path(tmp) / "v.mp3", 1, 880); v, _ = pc.voice_import(Path(tmp) / "v.mp3", tmp)
            d = _deck(1, 1); d["slides"][1]["voice"] = v
            mp4 = Path(tmp) / "o.mp4"; pc.export_mp4(d, mp4)           # voix seule
            info = subprocess.run([FP, "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "csv=p=0", str(mp4)], capture_output=True, text=True).stdout
            self.assertIn("audio", info); self.assertIn("video", info)
            back = Path(tmp) / "retour.wav"; subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(mp4), "-ac", "1", "-ar", str(pc.VOICE_RATE), str(back)], check=True)
            self.assertLess(_peak(back, 0.05, 0.9), 300); self.assertGreater(_peak(back, 1.1, 1.8), 3000)   # silence sur la diapositive 1, voix sur la 2
            d["audio"] = str(Path(tmp) / "m.mp3"); mp4b = Path(tmp) / "o2.mp4"; pc.export_mp4(d, mp4b)   # voix + musique de fond
            self.assertIn("audio", subprocess.run([FP, "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(mp4b)], capture_output=True, text=True).stdout)
            pptx = Path(tmp) / "o.pptx"; pc.export_pptx(d, pptx)       # PowerPoint : aucune voix
            import zipfile
            names = zipfile.ZipFile(pptx).namelist(); self.assertFalse([n for n in names if "media" in n and n.endswith((".wav", ".mp3"))])


if __name__ == "__main__":
    unittest.main()
