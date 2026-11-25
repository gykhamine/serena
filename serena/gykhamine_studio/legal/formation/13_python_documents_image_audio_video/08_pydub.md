```text
========================================================================================
  BIBLE PYDUB — RÉFÉRENCE EXHAUSTIVE DU MODULE
  LÉGENDE : [seg] = AudioSegment | [fx] = effets | [sil] = silence | [gen] = generators
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [seg]  Charger un fichier audio  —  AudioSegment.from_*                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Charger un fichier audio depuis le disque ou des bytes.
  POURQUOI     : Point d'entrée unique de Pydub. Tous les formats via FFmpeg.
  CONTEXTE     : MP3, WAV, OGG, FLAC, AAC, M4A, AIFF, et tout format FFmpeg.

  ── CHARGEMENT PAR FORMAT ────────────────────────────────────────────────────────
    from pydub import AudioSegment

    audio = AudioSegment.from_file("son.mp3")              Détection automatique
    audio = AudioSegment.from_file("son.mp3",
        format="mp3")                                      Format explicite
    audio = AudioSegment.from_mp3("son.mp3")               Raccourci MP3
    audio = AudioSegment.from_wav("son.wav")               Raccourci WAV
    audio = AudioSegment.from_ogg("son.ogg")               Raccourci OGG
    audio = AudioSegment.from_flv("son.flv")               Raccourci FLV
    audio = AudioSegment.from_file("son.m4a", format="m4a")  M4A / AAC
    audio = AudioSegment.from_file("son.aac", format="aac")  AAC
    audio = AudioSegment.from_file("son.flac",format="flac") FLAC
    audio = AudioSegment.from_file("video.mp4",
        format="mp4")                                      Extrait l'audio d'une vidéo

  ── CHARGEMENT DEPUIS LA MÉMOIRE ─────────────────────────────────────────────────
    import io
    audio = AudioSegment.from_file(io.BytesIO(bytes_data),
        format="mp3")                                      Depuis bytes en mémoire
    audio = AudioSegment.from_file(fichier_ouvert,
        format="wav")                                      Depuis un objet fichier

  ── CRÉER DEPUIS DES DONNÉES BRUTES ──────────────────────────────────────────────
    audio = AudioSegment(
        data=raw_bytes,                                    Bytes PCM bruts
        sample_width=2,                                    Largeur d'échantillon (1, 2, 4)
        frame_rate=44100,                                  Fréquence d'échantillonnage (Hz)
        channels=2)                                        Canaux (1=mono, 2=stéréo)

  ── CONFIGURER FFMPEG ────────────────────────────────────────────────────────────
    AudioSegment.converter  = "/chemin/vers/ffmpeg"        Chemin FFmpeg custom
    AudioSegment.ffmpeg     = "/chemin/vers/ffmpeg"        Alias
    AudioSegment.ffprobe    = "/chemin/vers/ffprobe"       Chemin FFprobe custom

  EXEMPLES     :
    from pydub import AudioSegment
    audio = AudioSegment.from_file("podcast.mp3")
    print(f"Durée : {len(audio) / 1000:.1f}s")
    print(f"Canaux : {audio.channels}")
    print(f"Sample rate : {audio.frame_rate} Hz")
    print(f"Sample width : {audio.sample_width} octets")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [seg]  Attributs d'un AudioSegment                                               │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Propriétés d'un segment audio chargé.
  POURQUOI     : Inspecter les caractéristiques techniques avant traitement.

  ATTRIBUTS :
    len(audio)                                   Durée en millisecondes (int)
    audio.duration_seconds                       Durée en secondes (float)
    audio.channels                               Nombre de canaux (1=mono, 2=stéréo)
    audio.frame_rate                             Fréquence d'échantillonnage (Hz)
    audio.sample_width                           Largeur d'échantillon en octets (1, 2, 4)
    audio.frame_width                            Largeur d'une frame (channels × sample_width)
    audio.frame_count()                          Nombre total de frames
    audio.max                                    Valeur d'amplitude maximale
    audio.max_dBFS                               Amplitude max en dBFS (0 = plein)
    audio.rms                                    Valeur RMS (Root Mean Square)
    audio.dBFS                                   Niveau RMS en dBFS
    audio.raw_data                               Bytes PCM bruts
    audio.array_type                             Type array (ex: "h" pour int16)

  EXEMPLES     :
    print(f"Durée      : {audio.duration_seconds:.2f}s")
    print(f"dBFS       : {audio.dBFS:.1f} dBFS")
    print(f"Max dBFS   : {audio.max_dBFS:.1f} dBFS")
    print(f"Frame rate : {audio.frame_rate} Hz")
    print(f"Channels   : {audio.channels}")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [seg]  Découpe et navigation  —  slicing                                         │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Extraire des portions d'un AudioSegment. Toutes les durées en ms.
  POURQUOI     : Couper l'intro, extraire un segment, découper un podcast.
  CONTEXTE     : Slicing Python standard — très intuitif.

  FONCTIONS PRINCIPALES :
    audio[0:5000]                                Premières 5 secondes (0 à 5000 ms)
    audio[10000:20000]                           De 10s à 20s
    audio[-5000:]                                5 dernières secondes
    audio[:30000]                                30 premières secondes
    audio[5000:]                                 Tout après 5 secondes
    audio[::2]                                   Une frame sur deux (accélère ×2)

  CONVERSION DE TEMPS → MS :
    # Helpers pratiques
    def s(secondes): return int(secondes * 1000)
    def m(minutes):  return int(minutes * 60 * 1000)
    def hms(h, mi, s): return (h*3600 + mi*60 + s) * 1000

    audio[s(10):s(25)]                           De 10s à 25s
    audio[m(1):m(2)+s(30)]                       De 1min à 1min30
    audio[hms(0,1,15):hms(0,2,45)]               De 1:15 à 2:45

  EXEMPLES     :
    # Supprimer les 3 premières et dernières secondes
    propre = audio[3000:-3000]

    # Extraire le refrain (1:10 → 1:45)
    refrain = audio[70000:105000]

    # Découper en segments de 30 secondes
    segments = [audio[i:i+30000]
                for i in range(0, len(audio), 30000)]


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [seg]  Concaténation et combinaison  —  + / overlay / append                     │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Assembler, superposer et enchaîner des segments audio.
  POURQUOI     : Montage audio, mixage, création de playlists.

  ── CONCATÉNATION ────────────────────────────────────────────────────────────────
    resultat = seg1 + seg2                       Enchaîne seg2 après seg1
    resultat = seg1 + seg2 + seg3                Enchaîne plusieurs segments
    from pydub import AudioSegment
    silence = AudioSegment.silent(duration=1000) Silence d'1 seconde
    resultat = seg1 + silence + seg2             Avec pause entre les deux

  ── SUPERPOSITION (OVERLAY) ──────────────────────────────────────────────────────
    mixe = base.overlay(son)                     Superpose son sur base (début)
    mixe = base.overlay(son, position=5000)      Superpose à partir de 5s
    mixe = base.overlay(son, position=5000,
        loop=True)                               Boucle le son si plus court que base
    mixe = base.overlay(son, position=5000,
        times=3)                                 Répète le son 3 fois
    mixe = base.overlay(son, gain_during_overlay=-6)  Baisse base de 6dB pendant overlay

  ── RÉPÉTITION ───────────────────────────────────────────────────────────────────
    boucle = audio * 3                           Répète 3 fois
    boucle = audio * 10                          Répète 10 fois

  ── APPEND AVEC FONDU ENCHAÎNÉ ───────────────────────────────────────────────────
    fondu = seg1.append(seg2,
        crossfade=1000)                          Fondu enchaîné de 1 seconde

  EXEMPLES     :
    # Podcast : intro + contenu + outro
    intro   = AudioSegment.from_mp3("intro.mp3")
    contenu = AudioSegment.from_mp3("episode.mp3")
    outro   = AudioSegment.from_mp3("outro.mp3")
    pause   = AudioSegment.silent(duration=500)

    final = intro + pause + contenu + pause + outro
    final.export("podcast_final.mp3", format="mp3")

    # Musique de fond sous une voix
    voix    = AudioSegment.from_mp3("voix.mp3")
    musique = AudioSegment.from_mp3("fond.mp3") - 15  # -15 dB
    mixe    = voix.overlay(musique, loop=True)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [seg]  Volume et niveaux  —  dBFS / apply_gain / normalize                       │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Contrôler et normaliser le volume d'un segment audio.
  POURQUOI     : Normalisation, ducking, compression, équilibrage des niveaux.

  ── MODIFIER LE VOLUME ───────────────────────────────────────────────────────────
    audio + 6                                    Augmente de 6 dB
    audio - 6                                    Baisse de 6 dB
    audio + 3.5                                  Augmente de 3.5 dB
    audio.apply_gain(6)                          Applique un gain (identique à +)
    audio.apply_gain(-10)                        Réduit de 10 dB

  ── NORMALISATION ────────────────────────────────────────────────────────────────
    audio.normalize()                            Normalise au maximum sans écrêtage
    audio.normalize(headroom=0.1)                Avec marge de 0.1 dB

    # Normalisation manuelle à une cible (ex: -14 dBFS)
    cible_dBFS = -14.0
    gain = cible_dBFS - audio.dBFS
    audio_norm = audio.apply_gain(gain)

  ── GAIN PROGRESSIF (FADE) ───────────────────────────────────────────────────────
    audio.fade_in(duration=2000)                 Fondu d'entrée de 2 secondes
    audio.fade_out(duration=2000)                Fondu de sortie de 2 secondes
    audio.fade(to_gain=-6.0,
        start=0, end=3000)                       Fade de 0 à -6 dB entre 0 et 3s
    audio.fade(from_gain=-6.0,
        start=0, duration=3000)                  Fade depuis -6 dB
    audio.fade(to_gain=0.0, from_gain=-120,
        start=0, duration=2000)                  Fondu d'entrée depuis le silence

  EXEMPLES     :
    # Normaliser tous les fichiers d'un dossier à -16 dBFS
    import os
    cible = -16.0
    for f in os.listdir("."):
        if f.endswith(".mp3"):
            seg = AudioSegment.from_mp3(f)
            gain = cible - seg.dBFS
            (seg + gain).export(f"norm_{f}", format="mp3")

    # Fondu entrée + sortie
    audio = (audio
             .fade_in(1000)
             .fade_out(2000))


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [seg]  Conversion et format  —  set_frame_rate / set_channels / set_sample_width │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Convertir les paramètres techniques d'un segment audio.
  POURQUOI     : Uniformiser des fichiers de sources différentes avant de les mixer.

  FONCTIONS PRINCIPALES :
    audio.set_frame_rate(44100)                  Convertit à 44100 Hz
    audio.set_frame_rate(22050)                  Convertit à 22050 Hz
    audio.set_frame_rate(16000)                  Convertit à 16000 Hz (speech)
    audio.set_frame_rate(8000)                   Convertit à 8000 Hz (téléphonie)
    audio.set_channels(1)                        Convertit en mono
    audio.set_channels(2)                        Convertit en stéréo
    audio.set_sample_width(1)                    Convertit en 8 bits
    audio.set_sample_width(2)                    Convertit en 16 bits
    audio.set_sample_width(4)                    Convertit en 32 bits

    # Méthode tout-en-un
    audio = audio.set_frame_rate(44100)\
                 .set_channels(2)\
                 .set_sample_width(2)

  SPLIT / FUSION STÉRÉO :
    gauche, droite = audio.split_to_mono()       Sépare les canaux stéréo
    stereo = AudioSegment.from_mono_audiosegments(
        gauche, droite)                          Recombine deux mono en stéréo

  EXEMPLES     :
    # Uniformiser avant concatenation
    def normaliser_format(seg):
        return (seg
                .set_frame_rate(44100)
                .set_channels(2)
                .set_sample_width(2))

    segs = [normaliser_format(AudioSegment.from_file(f))
            for f in fichiers]
    final = sum(segs)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [seg]  Export  —  export                                                         │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Sauvegarder un AudioSegment dans un fichier ou des bytes.
  POURQUOI     : Finaliser le traitement, convertir entre formats.

  ── EXPORT FICHIER ───────────────────────────────────────────────────────────────
    audio.export("sortie.mp3", format="mp3")     Export MP3
    audio.export("sortie.wav", format="wav")     Export WAV
    audio.export("sortie.ogg", format="ogg")     Export OGG Vorbis
    audio.export("sortie.flac", format="flac")   Export FLAC
    audio.export("sortie.aac", format="adts")    Export AAC
    audio.export("sortie.m4a", format="mp4")     Export M4A

    audio.export("sortie.mp3",
        format="mp3",
        bitrate="192k",                          Débit binaire (128k, 192k, 320k)
        tags={"title": "Titre",                  Métadonnées ID3
              "artist": "Artiste",
              "album": "Album",
              "year": "2024",
              "comment": "Commentaire"},
        cover=open("cover.jpg","rb"),            Pochette (MP3)
        parameters=["-q:a", "0"],                Paramètres FFmpeg arbitraires
        id3v2_version="3",                       Version ID3 (3 ou 4)
        )

  ── EXPORT EN MÉMOIRE ────────────────────────────────────────────────────────────
    import io
    buffer = io.BytesIO()
    audio.export(buffer, format="mp3")
    buffer.seek(0)
    bytes_mp3 = buffer.read()

    # Ou directement
    buffer = audio.export(format="mp3")          Retourne un fichier-like object

  ── PARAMÈTRES FFMPEG ────────────────────────────────────────────────────────────
    # MP3 haute qualité (VBR)
    audio.export("hq.mp3", format="mp3",
        parameters=["-q:a", "0"])                VBR qualité max
    # AAC dans conteneur M4A
    audio.export("out.m4a", format="mp4",
        parameters=["-acodec", "aac",
                    "-b:a", "256k"])
    # Opus dans WebM
    audio.export("out.webm", format="webm",
        parameters=["-acodec", "libopus",
                    "-b:a", "128k"])

  EXEMPLES     :
    # Convertir un dossier de MP3 en WAV
    from pathlib import Path
    for mp3 in Path(".").glob("*.mp3"):
        AudioSegment.from_mp3(mp3).export(
            mp3.with_suffix(".wav"), format="wav")

    # Export en mémoire pour une API web
    buf = io.BytesIO()
    audio.export(buf, format="mp3", bitrate="128k")
    buf.seek(0)
    return buf.read()   # bytes à retourner dans la réponse HTTP


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [fx]  Effets audio  —  pydub.effects                                             │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Effets audio intégrés de Pydub.
  POURQUOI     : Normalisation, compression, inversion, annulation de silence.

  FONCTIONS PRINCIPALES :
    from pydub import effects

    effects.normalize(audio)                     Normalise au max sans écrêtage
    effects.normalize(audio, headroom=0.5)       Avec marge en dB

    effects.compress_dynamic_range(audio)        Compression dynamique
    effects.compress_dynamic_range(audio,
        threshold=-20.0,                         Seuil en dBFS
        ratio=4.0,                               Ratio de compression
        attack=5.0,                              Temps d'attaque (ms)
        release=50.0)                            Temps de relâchement (ms)

    effects.invert_phase(audio)                  Inverse la phase

    effects.low_pass_filter(audio, cutoff=3000)  Passe-bas à 3000 Hz
    effects.high_pass_filter(audio, cutoff=200)  Passe-haut à 200 Hz

    effects.strip_silence(audio,
        silence_len=1000,                        Durée min de silence à supprimer (ms)
        silence_thresh=-50)                      Seuil de silence en dBFS

    effects.speed_change(audio, speed=1.5)       Change la vitesse (avec pitch shift)
    effects.speedup(audio, playback_speed=1.5,   Accélère sans changer le pitch
        chunk_size=150,                          Taille des chunks (ms)
        crossfade=25)                            Fondu enchaîné entre chunks (ms)

    effects.eq(audio, focus_freq=1000,           Égalisation simple
        gain_dB=3.0)

  EXEMPLES     :
    from pydub import effects

    # Pipeline de traitement voix
    voix = AudioSegment.from_mp3("voix_brute.mp3")
    voix = effects.high_pass_filter(voix, 80)     # Coupe les basses fréquences
    voix = effects.compress_dynamic_range(voix,
        threshold=-20, ratio=3, attack=5, release=50)
    voix = effects.normalize(voix, headroom=1.0)
    voix.export("voix_traitee.mp3", format="mp3", bitrate="192k")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [sil]  Détection et gestion du silence  —  pydub.silence                         │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Détecter, découper et supprimer les silences.
  POURQUOI     : Nettoyer des enregistrements, segmenter automatiquement.
  CONTEXTE     : Transcription, segmentation de podcasts, VAD (Voice Activity Detection).

  FONCTIONS PRINCIPALES :
    from pydub.silence import (
        detect_silence,
        detect_nonsilent,
        split_on_silence,
        strip_silence,
    )

  ── DÉTECTION ────────────────────────────────────────────────────────────────────
    detect_silence(audio,
        min_silence_len=1000,                    Durée min silence (ms)
        silence_thresh=-50,                      Seuil silence (dBFS)
        seek_step=1)                             Pas de recherche (ms, 1=précis)
    # Retourne liste de [debut_ms, fin_ms]

    detect_nonsilent(audio,
        min_silence_len=500,
        silence_thresh=-40,
        seek_step=1)
    # Retourne liste de [debut_ms, fin_ms] des portions non-silencieuses

  ── DÉCOUPAGE SUR LES SILENCES ────────────────────────────────────────────────────
    chunks = split_on_silence(audio,
        min_silence_len=500,                     Silence min pour couper (ms)
        silence_thresh=audio.dBFS - 14,          Seuil (souvent dBFS - 14)
        keep_silence=200,                        Garde N ms de silence aux bords
        seek_step=1)                             Précision de la recherche
    # Retourne liste d'AudioSegment

  ── SUPPRESSION DES SILENCES ─────────────────────────────────────────────────────
    strip_silence(audio,
        silence_len=1000,
        silence_thresh=-50,
        padding=100)                             Padding à conserver autour des sons

  EXEMPLES     :
    from pydub.silence import split_on_silence, detect_nonsilent

    audio = AudioSegment.from_mp3("interview.mp3")

    # Détecter les plages parlées
    plages = detect_nonsilent(audio,
        min_silence_len=300,
        silence_thresh=audio.dBFS - 16)
    print(f"{len(plages)} segments de parole détectés")

    # Découper sur les silences
    chunks = split_on_silence(audio,
        min_silence_len=700,
        silence_thresh=audio.dBFS - 14,
        keep_silence=100)

    # Exporter chaque chunk
    for i, chunk in enumerate(chunks):
        chunk.export(f"chunk_{i:03d}.mp3", format="mp3")

    # Assembler sans silences (compression temporelle)
    silence_reduit = AudioSegment.silent(150)
    compact = silence_reduit.join(chunks)
    compact.export("sans_silences.mp3", format="mp3")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [gen]  Générateurs de signaux  —  pydub.generators                               │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Générer des signaux audio synthétiques.
  POURQUOI     : Bips, tonalités de test, sons synthétiques, alertes.

  FONCTIONS PRINCIPALES :
    from pydub.generators import (
        Sine, Square, Sawtooth, Triangle,
        WhiteNoise, Pulse
    )

    Sine(440).to_audio_segment(duration=1000)    Sinusoïde 440 Hz (La) 1 seconde
    Square(440).to_audio_segment(duration=500)   Signal carré 440 Hz
    Sawtooth(440).to_audio_segment(duration=500) Signal en dent de scie
    Triangle(440).to_audio_segment(duration=500) Signal triangulaire
    WhiteNoise().to_audio_segment(duration=2000) Bruit blanc 2 secondes
    Pulse(440, duty_cycle=0.3).to_audio_segment(500) Impulsion 440 Hz

    # Avec volume
    Sine(440, volume=-10).to_audio_segment(1000) À -10 dBFS

  EXEMPLES     :
    from pydub.generators import Sine, WhiteNoise

    # Bip d'alerte (3 bips de 200ms)
    bip   = Sine(1000).to_audio_segment(200) - 3  # 1000 Hz, -3 dBFS
    pause = AudioSegment.silent(100)
    alerte = bip + pause + bip + pause + bip

    # Gamme do majeur
    notes = [261, 293, 329, 349, 392, 440, 494, 523]  # Hz
    gamme = sum(Sine(n).to_audio_segment(500) for n in notes)
    gamme.export("gamme.wav", format="wav")

    # Fond sonore avec bruit blanc atténué
    fond = WhiteNoise().to_audio_segment(5000) - 30  # Très doux


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [seg]  Lecture en temps réel  —  playback                                        │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lire de l'audio directement depuis Python.
  POURQUOI     : Prévisualiser sans exporter, prototypage rapide.
  CONTEXTE     : Nécessite simpleaudio ou pyaudio installé.

  FONCTIONS PRINCIPALES :
    from pydub.playback import play

    play(audio)                                  Lit le segment (bloquant)
    play(audio[0:5000])                          Lit les 5 premières secondes

    # Non-bloquant avec simpleaudio
    import simpleaudio as sa
    raw = audio.raw_data
    obj = sa.play_buffer(raw,
        num_channels=audio.channels,
        bytes_per_sample=audio.sample_width,
        sample_rate=audio.frame_rate)
    obj.wait_done()                              Attend la fin
    obj.stop()                                   Arrête la lecture

  EXEMPLES     :
    from pydub import AudioSegment
    from pydub.playback import play

    audio = AudioSegment.from_mp3("test.mp3")
    play(audio[:5000])   # Écoute les 5 premières secondes


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [seg]  Interopérabilité  —  NumPy / bytes / fichiers                             │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Convertir entre AudioSegment, NumPy et bytes bruts.
  POURQUOI     : Intégration avec librosa, scipy, pytorch audio, etc.

  ── PYDUB ↔ NUMPY ────────────────────────────────────────────────────────────────
    import numpy as np

    # AudioSegment → NumPy
    samples = np.array(audio.get_array_of_samples())
    # Pour stéréo : reshape
    if audio.channels == 2:
        samples = samples.reshape((-1, 2))
    # Normaliser entre -1 et 1
    samples_f = samples.astype(np.float32) / (2**(8*audio.sample_width-1))

    # NumPy → AudioSegment
    samples_int = (samples_f * 32767).astype(np.int16)
    audio_out = AudioSegment(
        samples_int.tobytes(),
        frame_rate=audio.frame_rate,
        sample_width=2,
        channels=audio.channels)

  ── PYDUB ↔ BYTES PCM ────────────────────────────────────────────────────────────
    raw = audio.raw_data                         Bytes PCM bruts
    audio2 = AudioSegment(
        data=raw,
        sample_width=audio.sample_width,
        frame_rate=audio.frame_rate,
        channels=audio.channels)

  ── PYDUB ↔ LIBROSA ──────────────────────────────────────────────────────────────
    import librosa, io

    # AudioSegment → librosa (float32 mono)
    buf = io.BytesIO()
    audio.export(buf, format="wav")
    buf.seek(0)
    y, sr = librosa.load(buf, sr=None, mono=True)

    # librosa → AudioSegment
    pcm = (y * 32767).astype(np.int16).tobytes()
    seg = AudioSegment(pcm, frame_rate=sr,
        sample_width=2, channels=1)

  EXEMPLES     :
    # Analyser le spectre avec scipy
    import numpy as np
    from scipy import signal

    samples = np.array(audio.get_array_of_samples(), dtype=np.float32)
    samples /= np.iinfo(np.int16).max
    freqs, times, Sxx = signal.spectrogram(samples, audio.frame_rate)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [seg]  Recettes avancées  —  patterns courants                                   │
└────────────────────────────────────────────────────────────────────────────────────┘

  ── CONVERTIR UN DOSSIER ENTIER ──────────────────────────────────────────────────
    from pathlib import Path

    for fichier in Path("entree").glob("*.mp3"):
        audio = AudioSegment.from_mp3(fichier)
        audio.export(
            Path("sortie") / fichier.with_suffix(".wav").name,
            format="wav")

  ── DÉCOUPER UN LONG FICHIER EN CHAPITRES ────────────────────────────────────────
    chapitres = [
        ("intro",     0,      120000),
        ("chapitre1", 120000, 600000),
        ("chapitre2", 600000, 1200000),
    ]
    audio = AudioSegment.from_mp3("long.mp3")
    for nom, debut, fin in chapitres:
        audio[debut:fin].export(f"{nom}.mp3",
            format="mp3", bitrate="128k")

  ── KARAOKÉ (SUPPRESSION DE VOIX) ────────────────────────────────────────────────
    # Technique : soustraction de phase (mono center)
    gauche, droite = audio.split_to_mono()
    gauche_inv = gauche.invert_phase()
    karaoke = gauche_inv.overlay(droite)
    karaoke.export("karaoke.mp3", format="mp3")

  ── DUCK AUDIO (BAISSE AUTO AU MOMENT DE LA VOIX) ────────────────────────────────
    from pydub.silence import detect_nonsilent

    voix    = AudioSegment.from_mp3("voix.mp3")
    musique = AudioSegment.from_mp3("musique.mp3") - 5

    plages_voix = detect_nonsilent(voix,
        min_silence_len=300,
        silence_thresh=voix.dBFS - 16)

    musique_duck = musique
    for debut, fin in plages_voix:
        segment = musique_duck[debut:fin] - 10
        musique_duck = (musique_duck[:debut]
                        + segment
                        + musique_duck[fin:])

    final = musique_duck.overlay(voix)
    final.export("avec_duck.mp3", format="mp3")

  ── CRÉER UNE PLAYLIST AVEC FONDUS ENCHAÎNÉS ─────────────────────────────────────
    from pathlib import Path

    fichiers = sorted(Path(".").glob("*.mp3"))
    playlist = AudioSegment.empty()

    for f in fichiers:
        seg = AudioSegment.from_mp3(f)
        seg = seg.fade_in(500).fade_out(1000)
        if len(playlist) > 0:
            playlist = playlist.append(seg, crossfade=1000)
        else:
            playlist = seg

    playlist.export("playlist.mp3", format="mp3",
        bitrate="320k",
        tags={"album": "Ma Playlist"})

  ── TRANSCRIRE AVEC WHISPER (PYDUB + OPENAI) ────────────────────────────────────
    import io, openai
    from pydub import AudioSegment

    audio = AudioSegment.from_mp3("podcast.mp3")
    # Découper en chunks de 10min max (limite Whisper = 25 Mo)
    chunk_ms = 10 * 60 * 1000
    transcription = ""

    for i, debut in enumerate(range(0, len(audio), chunk_ms)):
        chunk = audio[debut:debut+chunk_ms]
        buf = io.BytesIO()
        chunk.export(buf, format="mp3", bitrate="64k")
        buf.seek(0)
        buf.name = f"chunk_{i}.mp3"
        result = openai.audio.transcriptions.create(
            model="whisper-1", file=buf)
        transcription += result.text + " "

    print(transcription)


========================================================================================
  RÉCAPITULATIF PYDUB
========================================================================================

  TÂCHE                              MÉTHODE / FONCTION
  ─────────────────────────────────────────────────────────────────────────────────
  Charger un fichier                 AudioSegment.from_file("f.mp3")
  Charger MP3                        AudioSegment.from_mp3("f.mp3")
  Charger depuis bytes               AudioSegment.from_file(io.BytesIO(data), format=)
  Durée                              len(audio) → ms  |  audio.duration_seconds
  Niveau sonore                      audio.dBFS  |  audio.max_dBFS  |  audio.rms
  Découper                           audio[debut_ms:fin_ms]
  Concaténer                         seg1 + seg2
  Répéter                            audio * N
  Superposer                         base.overlay(son, position=ms)
  Fondu enchaîné                     seg1.append(seg2, crossfade=ms)
  Augmenter le volume                audio + 6
  Baisser le volume                  audio - 6
  Normaliser                         effects.normalize(audio)
  Compresser la dynamique            effects.compress_dynamic_range(audio)
  Fondu d'entrée                     audio.fade_in(ms)
  Fondu de sortie                    audio.fade_out(ms)
  Passe-bas                          effects.low_pass_filter(audio, Hz)
  Passe-haut                         effects.high_pass_filter(audio, Hz)
  Changer le sample rate             audio.set_frame_rate(44100)
  Convertir en mono                  audio.set_channels(1)
  Séparer stéréo                     audio.split_to_mono()
  Changer la vitesse                 effects.speedup(audio, playback_speed=1.5)
  Détecter les silences              detect_silence(audio, min_silence_len, thresh)
  Découper sur silences              split_on_silence(audio, ...)
  Supprimer les silences             strip_silence(audio, ...)
  Générer une tonalité               Sine(440).to_audio_segment(ms)
  Bruit blanc                        WhiteNoise().to_audio_segment(ms)
  Export MP3                         audio.export("f.mp3", format="mp3", bitrate=)
  Export en mémoire                  audio.export(io.BytesIO(), format="mp3")
  Vers NumPy                         np.array(audio.get_array_of_samples())
  Lire en temps réel                 from pydub.playback import play; play(audio)
  Créer silence                      AudioSegment.silent(duration=ms)

  ── UNITÉS DE TEMPS ──────────────────────────────────────────────────────────────
  ⚠️  Pydub utilise TOUJOURS les MILLISECONDES (ms) pour les durées et positions.
      len(audio)   → millisecondes
      audio[0:5000] → 0 à 5 secondes
      Pour convertir : secondes × 1000 = millisecondes

  ── NIVEAUX SONORES ──────────────────────────────────────────────────────────────
  dBFS (dB Full Scale) : 0 dBFS = signal maximum, valeurs négatives en dessous
  audio.dBFS         → niveau RMS moyen
  audio.max_dBFS     → pic maximum
  Cible typique voix : -16 à -14 dBFS (streaming)
  Musique Spotify    : -14 dBFS (LUFS intégré)

  ── DÉPENDANCES ──────────────────────────────────────────────────────────────────
  FFmpeg     Requis — encodage/décodage de tous les formats non-WAV
  simpleaudio ou pyaudio   Optionnel — pour pydub.playback.play()
  numpy      Optionnel — interopérabilité avec le monde scientifique

========================================================================================
```
