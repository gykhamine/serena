```text
========================================================================================
  BIBLE PYAUDIO — RÉFÉRENCE EXHAUSTIVE DU MODULE
  LÉGENDE : [pa] = PyAudio instance | [str] = Stream | [dev] = Device
            [fmt] = Format | [cb] = Callback | [wav] = wave module
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [pa]  Initialisation  —  PyAudio()                                               │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Initialiser et fermer l'interface PyAudio (wrappeur PortAudio).
  POURQUOI     : Point d'entrée unique. Toujours fermer proprement pour libérer les ressources.
  CONTEXTE     : Enregistrement micro, lecture audio, traitement temps réel.

  ── INSTANCIATION ────────────────────────────────────────────────────────────────
    import pyaudio

    pa = pyaudio.PyAudio()                       Initialise PortAudio
    pa.terminate()                               Libère toutes les ressources

  ── GESTIONNAIRE DE CONTEXTE (RECOMMANDÉ) ────────────────────────────────────────
    # PyAudio n'a pas de __enter__/__exit__ natif → wrapper manuel
    class AudioContext:
        def __enter__(self):
            self.pa = pyaudio.PyAudio()
            return self.pa
        def __exit__(self, *args):
            self.pa.terminate()

    with AudioContext() as pa:
        stream = pa.open(...)

  ── VERSION ET INFOS ──────────────────────────────────────────────────────────────
    pyaudio.get_portaudio_version()              Numéro de version PortAudio (int)
    pyaudio.get_portaudio_version_text()         Version PortAudio (str)
    pa.get_version()                             Alias
    pa.get_version_info()                        Version PyAudio

  ── FORMATS AUDIO ────────────────────────────────────────────────────────────────
    pyaudio.paFloat32                            Float 32 bits (−1.0 à 1.0)
    pyaudio.paInt32                              Entier 32 bits signé
    pyaudio.paInt24                              Entier 24 bits signé
    pyaudio.paInt16                              Entier 16 bits signé (le plus courant)
    pyaudio.paInt8                               Entier 8 bits signé
    pyaudio.paUInt8                              Entier 8 bits non signé
    pyaudio.paCustomFormat                       Format personnalisé

    pa.get_sample_size(pyaudio.paInt16)          Taille en octets d'un échantillon (2)
    pa.get_sample_size(pyaudio.paFloat32)        Taille en octets (4)

  EXEMPLES     :
    import pyaudio
    pa = pyaudio.PyAudio()
    print(f"PortAudio : {pyaudio.get_portaudio_version_text()}")
    print(f"Périphériques : {pa.get_device_count()}")
    pa.terminate()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [dev]  Périphériques audio  —  get_device_info_by_index / get_default_*          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lister et inspecter les périphériques audio disponibles.
  POURQUOI     : Choisir le bon micro ou haut-parleur, vérifier les capacités.
  CONTEXTE     : Multi-périphériques, sélection d'entrée/sortie spécifique.

  ── NOMBRE ET LISTE ──────────────────────────────────────────────────────────────
    pa.get_device_count()                        Nombre total de périphériques

    for i in range(pa.get_device_count()):
        info = pa.get_device_info_by_index(i)
        print(i, info["name"])

  ── INFOS D'UN PÉRIPHÉRIQUE ──────────────────────────────────────────────────────
    info = pa.get_device_info_by_index(i)        Dict d'infos du périphérique i
    info = pa.get_device_info_by_name("Micro")   Par nom (recherche exacte)

    info["index"]                                Index du périphérique
    info["name"]                                 Nom du périphérique
    info["hostApi"]                              Index de l'API hôte
    info["maxInputChannels"]                     Canaux d'entrée max (0 si sortie seule)
    info["maxOutputChannels"]                    Canaux de sortie max (0 si entrée seule)
    info["defaultSampleRate"]                    Sample rate par défaut (Hz)
    info["defaultLowInputLatency"]               Latence d'entrée basse (s)
    info["defaultHighInputLatency"]              Latence d'entrée haute (s)
    info["defaultLowOutputLatency"]              Latence de sortie basse (s)
    info["defaultHighOutputLatency"]             Latence de sortie haute (s)
    info["structVersion"]                        Version de la structure

  ── PÉRIPHÉRIQUES PAR DÉFAUT ─────────────────────────────────────────────────────
    pa.get_default_input_device_info()           Périphérique d'entrée par défaut
    pa.get_default_output_device_info()          Périphérique de sortie par défaut
    pa.get_default_host_api_info()               API hôte par défaut

  ── API HÔTE ─────────────────────────────────────────────────────────────────────
    pa.get_host_api_count()                      Nombre d'APIs hôtes
    pa.get_host_api_info_by_index(i)             Infos d'une API hôte
    pa.get_default_host_api_info()               API hôte par défaut
    pa.get_host_api_info_by_type(pyaudio.paALSA) API par type
    pyaudio.paInDevelopment                      API en développement
    pyaudio.paDirectSound                        Windows DirectSound
    pyaudio.paMME                                Windows MME
    pyaudio.paASIO                               ASIO (pro audio Windows)
    pyaudio.paSoundManager                       macOS Sound Manager
    pyaudio.paCoreAudio                          macOS Core Audio
    pyaudio.paOSS                                Linux OSS
    pyaudio.paALSA                               Linux ALSA
    pyaudio.paAL                                 OpenAL
    pyaudio.paBeOS                               BeOS

  ── VÉRIFIER LA COMPATIBILITÉ ────────────────────────────────────────────────────
    pa.is_format_supported(
        rate=44100,
        input_device=0,
        input_channels=1,
        input_format=pyaudio.paInt16)            True si format supporté en entrée
    pa.is_format_supported(
        rate=44100,
        output_device=1,
        output_channels=2,
        output_format=pyaudio.paInt16)           True si format supporté en sortie

  EXEMPLES     :
    pa = pyaudio.PyAudio()

    # Lister tous les micros disponibles
    print("Périphériques d'entrée :")
    for i in range(pa.get_device_count()):
        info = pa.get_device_info_by_index(i)
        if info["maxInputChannels"] > 0:
            print(f"  [{i}] {info['name']} "
                  f"({info['maxInputChannels']} canaux, "
                  f"{info['defaultSampleRate']:.0f} Hz)")

    # Périphérique par défaut
    defaut = pa.get_default_input_device_info()
    print(f"Micro par défaut : {defaut['name']}")

    pa.terminate()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [str]  Ouvrir un stream  —  pa.open()                                            │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Créer un flux audio en entrée, en sortie ou bidirectionnel.
  POURQUOI     : Interface principale pour lire et enregistrer de l'audio.
  CONTEXTE     : Mode bloquant (simple) ou callback (temps réel, faible latence).

  ── PARAMÈTRES DE pa.open() ──────────────────────────────────────────────────────
    stream = pa.open(
        rate=44100,                              Fréquence d'échantillonnage (Hz)
        channels=1,                              Nombre de canaux (1=mono, 2=stéréo)
        format=pyaudio.paInt16,                  Format des échantillons
        input=True,                              Activer l'entrée (microphone)
        output=True,                             Activer la sortie (haut-parleur)
        input_device_index=None,                 Index du périphérique d'entrée
        output_device_index=None,                Index du périphérique de sortie
        frames_per_buffer=1024,                  Taille du buffer en frames
        start=True,                              Démarrer immédiatement (défaut True)
        input_host_api_specific_stream_info=None,
        output_host_api_specific_stream_info=None,
        stream_callback=None,                    Callback async (None = mode bloquant)
    )

  ── MODES D'UTILISATION ──────────────────────────────────────────────────────────
    # Entrée seule (microphone)
    stream = pa.open(rate=16000, channels=1,
        format=pyaudio.paInt16, input=True,
        frames_per_buffer=1024)

    # Sortie seule (haut-parleur)
    stream = pa.open(rate=44100, channels=2,
        format=pyaudio.paInt16, output=True,
        frames_per_buffer=1024)

    # Entrée + Sortie (full-duplex)
    stream = pa.open(rate=44100, channels=1,
        format=pyaudio.paInt16,
        input=True, output=True,
        frames_per_buffer=1024)

    # Avec périphérique spécifique
    stream = pa.open(rate=44100, channels=1,
        format=pyaudio.paInt16, input=True,
        input_device_index=2)

  ── MÉTHODES DU STREAM ───────────────────────────────────────────────────────────
    stream.read(num_frames)                      Lit N frames (bloquant)
    stream.read(num_frames,
        exception_on_overflow=True)              Lève une exception si overflow
    stream.read(num_frames,
        exception_on_overflow=False)             Ignore l'overflow (silencieux)
    stream.write(data)                           Écrit des bytes audio
    stream.write(data,
        num_frames=None)                         Nombre de frames explicite
    stream.start_stream()                        Démarre le stream (si start=False)
    stream.stop_stream()                         Stoppe le stream (pause)
    stream.close()                               Ferme le stream définitivement
    stream.is_active()                           True si le stream tourne
    stream.is_stopped()                          True si le stream est stoppé
    stream.get_read_available()                  Frames disponibles en lecture
    stream.get_write_available()                 Frames disponibles en écriture
    stream.get_time()                            Temps courant du stream (s)
    stream.get_input_latency()                   Latence d'entrée (s)
    stream.get_output_latency()                  Latence de sortie (s)
    stream.get_cpu_load()                        Charge CPU du stream (0.0-1.0)

  EXEMPLES     :
    pa = pyaudio.PyAudio()

    # Stream d'entrée avec gestion propre
    stream = pa.open(rate=44100, channels=1,
        format=pyaudio.paInt16, input=True,
        frames_per_buffer=1024)
    try:
        frames = stream.read(1024)
    finally:
        stream.stop_stream()
        stream.close()
    pa.terminate()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [str]  Mode bloquant  —  enregistrement et lecture synchrones                    │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Enregistrer depuis le micro ou lire vers le haut-parleur de façon bloquante.
  POURQUOI     : Simple à implémenter, idéal pour les scripts non temps-réel.
  CONTEXTE     : Enregistrement de durée fixe, lecture de fichier WAV.

  ── ENREGISTREMENT MICROPHONE ────────────────────────────────────────────────────
    import pyaudio, wave

    RATE       = 16000                           # Hz
    CHANNELS   = 1                               # Mono
    FORMAT     = pyaudio.paInt16                 # 16 bits
    CHUNK      = 1024                            # Frames par buffer
    DUREE      = 5                               # Secondes

    pa = pyaudio.PyAudio()
    stream = pa.open(
        rate=RATE, channels=CHANNELS,
        format=FORMAT, input=True,
        frames_per_buffer=CHUNK)

    print("Enregistrement...")
    frames = []
    nb_chunks = int(RATE / CHUNK * DUREE)
    for _ in range(nb_chunks):
        data = stream.read(CHUNK, exception_on_overflow=False)
        frames.append(data)
    print("Terminé.")

    stream.stop_stream()
    stream.close()
    pa.terminate()

    # Sauvegarder en WAV
    with wave.open("enregistrement.wav", "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(pa.get_sample_size(FORMAT))
        wf.setframerate(RATE)
        wf.writeframes(b"".join(frames))

  ── LECTURE D'UN FICHIER WAV ─────────────────────────────────────────────────────
    import pyaudio, wave

    CHUNK = 1024

    with wave.open("audio.wav", "rb") as wf:
        pa = pyaudio.PyAudio()
        stream = pa.open(
            format=pa.get_format_from_width(wf.getsampwidth()),
            channels=wf.getnchannels(),
            rate=wf.getframerate(),
            output=True,
            frames_per_buffer=CHUNK)

        data = wf.readframes(CHUNK)
        while data:
            stream.write(data)
            data = wf.readframes(CHUNK)

        stream.stop_stream()
        stream.close()
        pa.terminate()

  ── get_format_from_width ────────────────────────────────────────────────────────
    pa.get_format_from_width(1)                  paInt8  (1 octet)
    pa.get_format_from_width(2)                  paInt16 (2 octets)
    pa.get_format_from_width(3)                  paInt24 (3 octets)
    pa.get_format_from_width(4)                  paInt32 (4 octets)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [cb]  Mode callback  —  stream asynchrone non bloquant                           │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Utiliser une fonction de rappel pour traiter l'audio en temps réel.
  POURQUOI     : Faible latence, traitement continu, non bloquant pour le thread principal.
  CONTEXTE     : Effets en temps réel, visualisation live, pipeline de traitement.

  ── SIGNATURE DU CALLBACK ────────────────────────────────────────────────────────
    def callback(in_data,        # Bytes audio en entrée (None si output only)
                 frame_count,    # Nombre de frames demandées
                 time_info,      # Dict avec temps (input_buffer_adc_time, etc.)
                 status_flags):  # Drapeaux d'état (overflow, underflow…)
        # Traiter in_data...
        # Retourner (out_data, flag)
        return (out_data, pyaudio.paContinue)
        # ou
        return (None, pyaudio.paComplete)    # Arrêt propre
        # ou
        return (None, pyaudio.paAbort)       # Arrêt avec erreur

  FLAGS DE RETOUR :
    pyaudio.paContinue                           Continuer le stream
    pyaudio.paComplete                           Arrêt propre (après les données)
    pyaudio.paAbort                              Arrêt immédiat avec erreur

  STATUS FLAGS (entrée du callback) :
    pyaudio.paInputUnderflow                     Données d'entrée manquantes
    pyaudio.paInputOverflow                      Buffer d'entrée débordé
    pyaudio.paOutputUnderflow                    Buffer de sortie vide
    pyaudio.paOutputOverflow                     Buffer de sortie débordé
    pyaudio.paPrimingOutput                      Amorçage de la sortie

  TIME_INFO :
    time_info["input_buffer_adc_time"]           Temps ADC du buffer d'entrée
    time_info["current_time"]                    Temps courant du stream
    time_info["output_buffer_dac_time"]          Temps DAC du buffer de sortie

  ── CALLBACK ENTRÉE (ENREGISTREMENT ASYNC) ───────────────────────────────────────
    import pyaudio, threading

    frames = []
    terminé = threading.Event()

    def callback_enreg(in_data, frame_count, time_info, status):
        frames.append(in_data)
        return (None, pyaudio.paContinue)

    pa = pyaudio.PyAudio()
    stream = pa.open(
        rate=16000, channels=1,
        format=pyaudio.paInt16,
        input=True,
        frames_per_buffer=1024,
        stream_callback=callback_enreg)

    stream.start_stream()
    import time; time.sleep(5)         # Enregistre pendant 5 secondes
    stream.stop_stream()
    stream.close()
    pa.terminate()

  ── CALLBACK SORTIE (LECTURE ASYNC) ──────────────────────────────────────────────
    import wave, pyaudio

    with wave.open("audio.wav", "rb") as wf:
        pa = pyaudio.PyAudio()

        def callback_lecture(in_data, frame_count, time_info, status):
            data = wf.readframes(frame_count)
            flag = pyaudio.paContinue if data else pyaudio.paComplete
            return (data, flag)

        stream = pa.open(
            format=pa.get_format_from_width(wf.getsampwidth()),
            channels=wf.getnchannels(),
            rate=wf.getframerate(),
            output=True,
            stream_callback=callback_lecture)

        stream.start_stream()
        while stream.is_active():
            import time; time.sleep(0.1)
        stream.stop_stream()
        stream.close()
        pa.terminate()

  ── CALLBACK FULL-DUPLEX (EFFET EN TEMPS RÉEL) ───────────────────────────────────
    import numpy as np

    def callback_effet(in_data, frame_count, time_info, status):
        # Conversion bytes → NumPy
        audio = np.frombuffer(in_data, dtype=np.int16).astype(np.float32)
        audio /= 32768.0                         # Normaliser entre -1 et 1

        # === APPLIQUER UN EFFET ICI ===
        audio *= 0.5                             # Réduire le volume de moitié
        # audio = np.clip(audio * 5, -1, 1)      # Saturation/distorsion
        # audio = audio[::-1]                    # Reverse (micro effet)

        out = (audio * 32768.0).astype(np.int16)
        return (out.tobytes(), pyaudio.paContinue)

    pa = pyaudio.PyAudio()
    stream = pa.open(
        rate=44100, channels=1,
        format=pyaudio.paInt16,
        input=True, output=True,
        frames_per_buffer=1024,
        stream_callback=callback_effet)

    stream.start_stream()
    input("Appuyer sur Entrée pour arrêter...")
    stream.stop_stream()
    stream.close()
    pa.terminate()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [wav]  Module wave  —  lire et écrire des fichiers WAV                           │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Le module wave de la stdlib Python, compagnon naturel de PyAudio.
  POURQUOI     : Lire et écrire des fichiers WAV sans dépendance externe.

  ── LECTURE WAV ──────────────────────────────────────────────────────────────────
    import wave

    with wave.open("audio.wav", "rb") as wf:
        wf.getnchannels()                        Nombre de canaux (1 ou 2)
        wf.getsampwidth()                        Largeur en octets (1, 2, 3, 4)
        wf.getframerate()                        Sample rate (Hz)
        wf.getnframes()                          Nombre total de frames
        wf.getcomptype()                         Type de compression ("NONE")
        wf.getcompname()                         Nom de la compression ("not compressed")
        wf.getparams()                           Tous les paramètres (namedtuple)
        wf.readframes(N)                         Lit N frames → bytes
        wf.readframes(wf.getnframes())           Lit tout
        wf.setpos(N)                             Positionne à la frame N
        wf.rewind()                              Revient au début
        wf.tell()                                Position courante (en frames)

  ── ÉCRITURE WAV ─────────────────────────────────────────────────────────────────
    with wave.open("sortie.wav", "wb") as wf:
        wf.setnchannels(1)                       Définit le nombre de canaux
        wf.setsampwidth(2)                       Largeur en octets (2 = 16 bits)
        wf.setframerate(44100)                   Sample rate
        wf.writeframes(b"".join(frames))         Écrit des bytes PCM
        wf.writeframesraw(data)                  Écrit sans mettre à jour le header

  ── DURÉE ET CALCULS ─────────────────────────────────────────────────────────────
    duree = wf.getnframes() / wf.getframerate()   Durée en secondes
    taille_frame = wf.getsampwidth() * wf.getnchannels()   Octets par frame

  EXEMPLES     :
    # Infos d'un fichier WAV
    with wave.open("son.wav", "rb") as wf:
        duree = wf.getnframes() / wf.getframerate()
        print(f"Durée    : {duree:.2f}s")
        print(f"Canaux   : {wf.getnchannels()}")
        print(f"Bits     : {wf.getsampwidth() * 8}")
        print(f"Rate     : {wf.getframerate()} Hz")
        print(f"Frames   : {wf.getnframes()}")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [str]  Interopérabilité  —  NumPy / bytes / pydub / scipy                        │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Convertir entre PyAudio bytes, NumPy arrays et autres bibliothèques.
  POURQUOI     : Traitement numérique du signal, ML audio, analyse spectrale.

  ── BYTES ↔ NUMPY ────────────────────────────────────────────────────────────────
    import numpy as np

    # Bytes (paInt16) → NumPy int16
    audio_int16 = np.frombuffer(raw_bytes, dtype=np.int16)

    # Bytes (paFloat32) → NumPy float32
    audio_f32 = np.frombuffer(raw_bytes, dtype=np.float32)

    # Normaliser int16 vers [-1.0, 1.0]
    audio_norm = audio_int16.astype(np.float32) / 32768.0

    # Stéréo : reshape
    audio_stereo = audio_int16.reshape(-1, 2)    # (frames, channels)
    gauche  = audio_stereo[:, 0]
    droite  = audio_stereo[:, 1]

    # NumPy float32 → bytes (paFloat32)
    raw = audio_f32.astype(np.float32).tobytes()

    # NumPy int16 → bytes (paInt16)
    raw = audio_int16.astype(np.int16).tobytes()

  ── PYAUDIO ↔ PYDUB ──────────────────────────────────────────────────────────────
    from pydub import AudioSegment

    # Bytes PyAudio → AudioSegment
    seg = AudioSegment(
        raw_bytes,
        frame_rate=44100,
        sample_width=2,                          # paInt16 = 2 octets
        channels=1)

    # AudioSegment → bytes PyAudio
    raw = seg.raw_data

  ── PYAUDIO ↔ SCIPY ──────────────────────────────────────────────────────────────
    from scipy.io import wavfile
    import numpy as np

    # WAV → scipy
    rate, data = wavfile.read("audio.wav")

    # scipy → bytes pour PyAudio
    raw = data.tobytes()

    # Analyse FFT d'un buffer PyAudio
    audio = np.frombuffer(raw_bytes, dtype=np.int16).astype(np.float32)
    fft = np.fft.rfft(audio)
    freqs = np.fft.rfftfreq(len(audio), d=1/44100)
    magnitudes = np.abs(fft)
    freq_dominante = freqs[np.argmax(magnitudes)]

  ── PYAUDIO ↔ SOUNDFILE ──────────────────────────────────────────────────────────
    import soundfile as sf
    import numpy as np

    # soundfile → bytes PyAudio
    data, rate = sf.read("audio.flac", dtype="int16")
    raw = data.tobytes()

    # Bytes PyAudio → soundfile
    audio = np.frombuffer(raw_bytes, dtype=np.int16)
    sf.write("sortie.flac", audio, 44100)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [str]  Recettes avancées  —  patterns courants                                   │
└────────────────────────────────────────────────────────────────────────────────────┘

  ── DÉTECTION D'ACTIVITÉ VOCALE (VAD SIMPLE) ─────────────────────────────────────
    import pyaudio, numpy as np

    RATE, CHUNK = 16000, 1024
    SEUIL_RMS   = 500                            # Ajuster selon le micro

    pa = pyaudio.PyAudio()
    stream = pa.open(rate=RATE, channels=1,
        format=pyaudio.paInt16, input=True,
        frames_per_buffer=CHUNK)

    print("Écoute en cours... (Ctrl+C pour arrêter)")
    try:
        while True:
            data  = stream.read(CHUNK, exception_on_overflow=False)
            audio = np.frombuffer(data, dtype=np.int16)
            rms   = np.sqrt(np.mean(audio.astype(np.float32)**2))
            if rms > SEUIL_RMS:
                print(f"🎙️  Voix détectée (RMS={rms:.0f})")
    except KeyboardInterrupt:
        pass
    finally:
        stream.stop_stream()
        stream.close()
        pa.terminate()

  ── ENREGISTREMENT DÉCLENCHÉ PAR LA VOIX ─────────────────────────────────────────
    import pyaudio, numpy as np, wave

    RATE, CHUNK  = 16000, 1024
    SEUIL        = 800
    SILENCE_MAX  = 30          # Chunks de silence avant d'arrêter

    pa = pyaudio.PyAudio()
    stream = pa.open(rate=RATE, channels=1,
        format=pyaudio.paInt16, input=True,
        frames_per_buffer=CHUNK)

    enregistrement, silence_cnt, actif = [], 0, False

    while True:
        data  = stream.read(CHUNK, exception_on_overflow=False)
        audio = np.frombuffer(data, dtype=np.int16)
        rms   = np.sqrt(np.mean(audio.astype(np.float32)**2))

        if rms > SEUIL:
            actif, silence_cnt = True, 0
            enregistrement.append(data)
        elif actif:
            enregistrement.append(data)
            silence_cnt += 1
            if silence_cnt > SILENCE_MAX:
                break                            # Silence trop long → fin

    stream.stop_stream(); stream.close(); pa.terminate()

    with wave.open("voix.wav", "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(RATE)
        wf.writeframes(b"".join(enregistrement))

  ── MONITEUR DE NIVEAU AUDIO (VU-MÈTRE) ─────────────────────────────────────────
    import pyaudio, numpy as np

    RATE, CHUNK = 44100, 2048

    pa = pyaudio.PyAudio()
    stream = pa.open(rate=RATE, channels=1,
        format=pyaudio.paFloat32, input=True,
        frames_per_buffer=CHUNK)

    try:
        while True:
            data  = stream.read(CHUNK, exception_on_overflow=False)
            audio = np.frombuffer(data, dtype=np.float32)
            rms   = np.sqrt(np.mean(audio**2))
            db    = 20 * np.log10(rms + 1e-10)
            barres = max(0, int((db + 60) * 0.8))
            print(f"\r[{'█' * barres:<48}] {db:+.1f} dBFS", end="", flush=True)
    except KeyboardInterrupt:
        print()
    finally:
        stream.stop_stream(); stream.close(); pa.terminate()

  ── ANALYSE SPECTRALE TEMPS RÉEL (FFT) ───────────────────────────────────────────
    import pyaudio, numpy as np

    RATE, CHUNK = 44100, 4096

    pa = pyaudio.PyAudio()
    stream = pa.open(rate=RATE, channels=1,
        format=pyaudio.paFloat32, input=True,
        frames_per_buffer=CHUNK)

    try:
        while True:
            data  = stream.read(CHUNK, exception_on_overflow=False)
            audio = np.frombuffer(data, dtype=np.float32)
            fft   = np.abs(np.fft.rfft(audio * np.hanning(len(audio))))
            freqs = np.fft.rfftfreq(CHUNK, 1/RATE)
            idx_max = np.argmax(fft)
            print(f"\rFréq dominante : {freqs[idx_max]:.0f} Hz"
                  f"  Amplitude : {20*np.log10(fft[idx_max]+1e-10):.1f} dB",
                  end="", flush=True)
    except KeyboardInterrupt:
        print()
    finally:
        stream.stop_stream(); stream.close(); pa.terminate()

  ── TRANSCRIRE AVEC WHISPER EN TEMPS RÉEL ────────────────────────────────────────
    import pyaudio, wave, io, numpy as np, openai

    RATE, CHUNK, DUREE = 16000, 1024, 5

    pa = pyaudio.PyAudio()
    stream = pa.open(rate=RATE, channels=1,
        format=pyaudio.paInt16, input=True,
        frames_per_buffer=CHUNK)

    while True:
        frames = [stream.read(CHUNK, exception_on_overflow=False)
                  for _ in range(int(RATE/CHUNK * DUREE))]
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(RATE)
            wf.writeframes(b"".join(frames))
        buf.seek(0); buf.name = "audio.wav"
        result = openai.audio.transcriptions.create(model="whisper-1", file=buf)
        print(f"Transcription : {result.text}")


========================================================================================
  RÉCAPITULATIF PYAUDIO
========================================================================================

  TÂCHE                              MÉTHODE / PATTERN
  ─────────────────────────────────────────────────────────────────────────────────
  Initialiser                        pa = pyaudio.PyAudio()
  Terminer                           pa.terminate()
  Lister les périphériques           pa.get_device_count() + get_device_info_by_index(i)
  Périphérique par défaut            pa.get_default_input_device_info()
  Vérifier compatibilité             pa.is_format_supported(rate, input_device, ...)
  Ouvrir stream entrée               pa.open(rate, channels, format, input=True, ...)
  Ouvrir stream sortie               pa.open(rate, channels, format, output=True, ...)
  Lire depuis micro (bloquant)       stream.read(frames_per_buffer)
  Écrire vers haut-parleur           stream.write(data)
  Stream callback (async)            pa.open(..., stream_callback=fn)
  Continuer le callback              return (data, pyaudio.paContinue)
  Arrêter le callback                return (None, pyaudio.paComplete)
  Status du stream                   stream.is_active() / stream.is_stopped()
  Fermer le stream                   stream.stop_stream() + stream.close()
  Taille d'un échantillon            pa.get_sample_size(pyaudio.paInt16)
  Format depuis largeur              pa.get_format_from_width(wf.getsampwidth())
  Bytes → NumPy                      np.frombuffer(data, dtype=np.int16)
  NumPy → bytes                      array.tobytes()
  Normaliser int16 → float           audio / 32768.0
  Lire WAV                           wave.open("f.wav","rb") + readframes()
  Écrire WAV                         wave.open("f.wav","wb") + writeframes()

  ── FORMATS ET TYPES NUMPY ───────────────────────────────────────────────────────
  FORMAT PYAUDIO    DTYPE NUMPY     TAILLE    PLAGE
  ─────────────────────────────────────────────────────────────────────────────────
  paInt8            np.int8         1 octet   -128 à 127
  paUInt8           np.uint8        1 octet   0 à 255
  paInt16           np.int16        2 octets  -32768 à 32767     ← le plus courant
  paInt24           (manuel)        3 octets  -8388608 à 8388607
  paInt32           np.int32        4 octets  -2^31 à 2^31-1
  paFloat32         np.float32      4 octets  -1.0 à 1.0         ← traitement DSP

  ── PARAMÈTRES COURANTS ──────────────────────────────────────────────────────────
  USAGE             RATE      CHANNELS  FORMAT       CHUNK
  ─────────────────────────────────────────────────────────────────────────────────
  Téléphonie        8000      1         paInt16      256
  Voix/Whisper      16000     1         paInt16      1024
  Audio standard    44100     2         paInt16      1024
  Audio HD          48000     2         paInt16      2048
  DSP/Traitement    44100     1         paFloat32    4096

  ── DÉPENDANCES ──────────────────────────────────────────────────────────────────
  PortAudio    Requis — bibliothèque C sous-jacente
  NumPy        Fortement recommandé — traitement des échantillons
  wave         Stdlib Python — lecture/écriture WAV
  Installation : pip install pyaudio
  Linux        : sudo apt install portaudio19-dev  puis pip install pyaudio
  macOS        : brew install portaudio  puis pip install pyaudio
  Windows      : pip install pyaudio  (wheels pré-compilés disponibles)

========================================================================================
```
