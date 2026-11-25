```text
========================================================================================
  BIBLE ESP32-S3 — RÉFÉRENCE EXHAUSTIVE
  esptool (Python) + MicroPython
  LÉGENDE : [esp] = esptool CLI | [mp] = MicroPython | [hw] = matériel/registres
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [esp]  INSTALLATION & CONNEXION  —  esptool.py                                    │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Outil Python officiel pour flasher, lire et configurer les ESP32-S3
  POURQUOI     : Indispensable avant tout démarrage — flash firmware, efface la puce
  CONTEXTE     : Ligne de commande, scripts CI/CD, automatisation de prod

  ── INSTALLATION ──────────────────────────────────────────────────────────────────
  pip install esptool                              Installe esptool
  pip install esptool --upgrade                   Met à jour esptool
  esptool.py version                              Affiche la version installée
  python -m esptool version                       Alternative via module Python

  ── DÉTECTION DU PORT ─────────────────────────────────────────────────────────────
  esptool.py --port /dev/ttyUSB0 chip_id          Linux — port USB série
  esptool.py --port /dev/ttyACM0 chip_id          Linux — port USB CDC (natif S3)
  esptool.py --port COM3 chip_id                  Windows
  esptool.py --port /dev/cu.usbmodem* chip_id     macOS
  esptool.py chip_id                              Détection automatique du port

  ── OPTIONS COMMUNES ──────────────────────────────────────────────────────────────
  --port /dev/ttyACM0                             Port série à utiliser
  --baud 921600                                   Vitesse de communication (défaut 115200)
  --baud 460800                                   Vitesse alternative stable
  --chip esp32s3                                  Force le chip cible
  --before default_reset                          Reset avant connexion (défaut)
  --before no_reset                               Pas de reset avant connexion
  --after hard_reset                              Reset matériel après flash
  --after no_reset                                Reste en mode bootloader après flash
  --no-stub                                       N'utilise pas le stub ROM (plus lent)
  --trace                                         Log niveau trace (debug)

  ── MISE EN MODE FLASH (BOOTLOADER) ───────────────────────────────────────────────
  MÉTHODE MANUELLE :
    1. Maintenir BOOT (GPIO0)
    2. Appuyer puis relâcher EN/RESET
    3. Relâcher BOOT
  MÉTHODE AUTO (si DTR/RTS câblés) :
    esptool.py --before default_reset ...         Géré automatiquement
  VÉRIFICATION :
    esptool.py chip_id                            Doit afficher "ESP32-S3"

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [esp]  INFORMATIONS PUCE  —  chip_id / flash_id / read_mac                        │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lit les métadonnées matérielles de l'ESP32-S3

  esptool.py chip_id                              ID unique de la puce
  esptool.py flash_id                             ID et taille de la flash
  esptool.py read_mac                             Adresse MAC de base
  esptool.py get_security_info                    Informations de sécurité / eFuses
  esptool.py flash_id | grep "Detected flash"    Taille flash détectée

  EXEMPLE DE SORTIE chip_id :
    Chip is ESP32-S3 (revision v0.1)
    Features: WiFi, BLE
    Crystal is 40MHz
    MAC: aa:bb:cc:dd:ee:ff

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [esp]  EFFACEMENT DE LA FLASH  —  erase_flash / erase_region                     │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Efface tout ou partie de la mémoire flash

  esptool.py erase_flash                          Efface TOUTE la flash (lent ~30s)
  esptool.py erase_region 0x0 0x10000             Efface une région (adresse, taille)
  esptool.py erase_region 0x9000 0x6000           Efface la partition NVS
  esptool.py erase_region 0x10000 0x100000        Efface la partition app
  esptool.py --baud 921600 erase_flash            Effacement rapide

  ADRESSES FLASH ESP32-S3 COMMUNES :
    0x0000     Bootloader
    0x8000     Table de partitions
    0x9000     NVS (stockage non-volatile)
    0xf000     PHY init data
    0x10000    Application principale
    0x3f0000   SPIFFS / LittleFS
    0x3f8000   OTA data

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [esp]  FLASH DU FIRMWARE  —  write_flash                                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Écrit un ou plusieurs binaires en flash

  ── FLASH MICROPYTHON ─────────────────────────────────────────────────────────────
  esptool.py --chip esp32s3 --port /dev/ttyACM0 erase_flash
  esptool.py --chip esp32s3 --port /dev/ttyACM0 --baud 460800 \
    write_flash -z 0x0 ESP32_GENERIC_S3-*.bin

  PARAMÈTRES write_flash :
    -z                                            Compresse les données (plus rapide)
    --flash_mode dio                              Mode flash DIO (défaut S3)
    --flash_mode qio                              Mode flash QIO (plus rapide)
    --flash_freq 80m                              Fréquence flash 80 MHz
    --flash_freq 40m                              Fréquence flash 40 MHz (défaut)
    --flash_size 4MB                              Taille flash explicite
    --flash_size 8MB                              Pour les modules 8 Mo
    --flash_size 16MB                             Pour les modules 16 Mo
    --flash_size detect                           Détection automatique (défaut)
    --verify                                     Vérifie après écriture
    --no-compress                                Pas de compression
    --erase-all                                  Efface avant d'écrire

  ── FLASH MULTI-FICHIERS ──────────────────────────────────────────────────────────
  esptool.py write_flash \
    0x0    bootloader.bin \
    0x8000 partition-table.bin \
    0x10000 app.bin                              Flash 3 binaires en une commande

  ── FLASH ESP-IDF (PROJET COMPLET) ───────────────────────────────────────────────
  idf.py flash                                   Flash via ESP-IDF (recommandé)
  idf.py -p /dev/ttyACM0 flash                   Avec port spécifique
  idf.py flash monitor                           Flash puis ouvre moniteur série

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [esp]  LECTURE DE LA FLASH  —  read_flash / verify_flash                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lit et sauvegarde le contenu de la flash

  esptool.py read_flash 0x0 0x400000 backup.bin           Lit 4 Mo depuis 0x0
  esptool.py read_flash 0x0 ALL flash_backup.bin           Lit toute la flash
  esptool.py read_flash 0x10000 0x100000 app_backup.bin   Lit uniquement l'app
  esptool.py read_flash 0x9000 0x6000 nvs_backup.bin      Sauvegarde NVS
  esptool.py verify_flash 0x0 firmware.bin                Vérifie firmware vs flash

  ASTUCE : Sauvegardez toujours avant d'effacer un module inconnu !

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [esp]  eFUSES & SÉCURITÉ  —  burn_efuse / espefuse.py                             │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Gestion des eFuses (one-time programmable)
  ATTENTION    : Les eFuses sont IRRÉVERSIBLES — une erreur est permanente

  pip install esptool                             espefuse.py inclus
  espefuse.py summary                            Affiche tous les eFuses
  espefuse.py --port /dev/ttyACM0 summary        Avec port spécifique
  espefuse.py dump                               Dump brut des eFuses
  espefuse.py get_custom_mac                     Lit la MAC personnalisée
  espefuse.py burn_efuse WR_DIS 1                Désactive l'écriture (IRRÉVERSIBLE)
  espefuse.py burn_custom_mac AA:BB:CC:DD:EE:FF  Définit une MAC custom

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [esp]  PARTITIONS  —  esptool + parttool.py                                       │
└────────────────────────────────────────────────────────────────────────────────────┘
  pip install esptool                             parttool.py inclus dans esp-idf

  parttool.py read_partition --partition-name nvs --output nvs.bin
  parttool.py write_partition --partition-name nvs --input nvs.bin
  parttool.py erase_partition --partition-name nvs
  parttool.py get_partition_info --partition-name app0

  TABLE DE PARTITIONS TYPIQUE ESP32-S3 (CSV) :
    # Name,   Type, SubType, Offset,  Size, Flags
    nvs,      data, nvs,     0x9000,  0x6000,
    phy_init, data, phy,     0xf000,  0x1000,
    factory,  app,  factory, 0x10000, 0x300000,
    spiffs,   data, spiffs,  0x310000,0xF0000,

========================================================================================
  MICROPYTHON — RÉFÉRENCE EXHAUSTIVE ESP32-S3
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  INSTALLATION MICROPYTHON SUR ESP32-S3                                       │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Flash MicroPython sur ESP32-S3 depuis zéro

  ── TÉLÉCHARGEMENT ────────────────────────────────────────────────────────────────
  URL officielle : https://micropython.org/download/ESP32_GENERIC_S3/
  Fichiers disponibles :
    ESP32_GENERIC_S3-*.bin                        Firmware standard (SPIRAM optionnel)
    ESP32_GENERIC_S3-SPIRAM_OCT-*.bin             Avec PSRAM Octal (8Mo RAM)
    ESP32_GENERIC_S3-FLASH_4M-*.bin               Pour flash 4 Mo

  ── FLASH COMPLET ─────────────────────────────────────────────────────────────────
  esptool.py --chip esp32s3 --port /dev/ttyACM0 erase_flash
  esptool.py --chip esp32s3 --port /dev/ttyACM0 --baud 460800 \
    write_flash -z 0x0 ESP32_GENERIC_S3-20241025-v1.24.0.bin

  ── ACCÈS REPL ────────────────────────────────────────────────────────────────────
  screen /dev/ttyACM0 115200                     Linux/macOS REPL
  picocom -b 115200 /dev/ttyACM0                 Alternative Linux
  putty COM3 115200                              Windows REPL
  mpremote connect /dev/ttyACM0                 Via mpremote (recommandé)
  Ctrl+C                                         Interrompt le programme en cours
  Ctrl+D                                         Soft reset (redémarre MicroPython)
  Ctrl+B                                         Mode REPL brut

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  OUTILS DE GESTION FICHIERS  —  mpremote / ampy / rshell                    │
└────────────────────────────────────────────────────────────────────────────────────┘
  pip install mpremote                            Outil officiel MicroPython
  pip install adafruit-ampy                      Alternative ampy
  pip install rshell                             Alternative rshell

  ── MPREMOTE (RECOMMANDÉ) ─────────────────────────────────────────────────────────
  mpremote ls                                    Liste les fichiers sur l'ESP
  mpremote ls /lib                               Liste le dossier /lib
  mpremote cat main.py                           Affiche un fichier
  mpremote cp main.py :main.py                   Copie fichier → ESP
  mpremote cp :main.py main.py                   Copie ESP → local
  mpremote cp -r lib/ :/lib/                     Copie dossier entier
  mpremote rm main.py                            Supprime un fichier
  mpremote mkdir /lib                            Crée un dossier
  mpremote run script.py                         Exécute un script sans le copier
  mpremote exec "import machine; print(machine.freq())"   Exécute du code inline
  mpremote repl                                  Ouvre le REPL interactif
  mpremote reset                                 Soft reset
  mpremote connect /dev/ttyACM0 ls              Avec port explicite

  ── MIPÀ (MicroPython Package Manager) ───────────────────────────────────────────
  mpremote mip install umqtt.simple              Installe un package MIP
  mpremote mip install github:user/repo          Depuis GitHub
  mpremote mip install aioble                   Installe aioble (BLE async)

  ── AMPY ──────────────────────────────────────────────────────────────────────────
  ampy --port /dev/ttyACM0 ls                   Liste fichiers
  ampy --port /dev/ttyACM0 put main.py          Copie → ESP
  ampy --port /dev/ttyACM0 get main.py          Copie ← ESP
  ampy --port /dev/ttyACM0 run script.py        Exécute sans copier
  ampy --port /dev/ttyACM0 rm main.py           Supprime

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  STRUCTURE DES FICHIERS MICROPYTHON                                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  /boot.py            Exécuté en premier au démarrage (config système)
  /main.py            Programme principal (après boot.py)
  /lib/               Bibliothèques tierces
  /lib/umqtt/         Exemple de lib MQTT
  webrepl_cfg.py      Config WebREPL (si utilisé)

  CYCLE DE DÉMARRAGE :
    1. ROM bootloader
    2. MicroPython firmware
    3. boot.py
    4. main.py
    (Ctrl+C pendant boot.py/main.py pour interrompre)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  MODULE machine  —  GPIO / PIN                                               │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Accès aux broches GPIO de l'ESP32-S3
  import machine
  from machine import Pin

  ── CONFIGURATION GPIO ────────────────────────────────────────────────────────────
  Pin(4, Pin.OUT)                                Sortie numérique
  Pin(4, Pin.IN)                                 Entrée numérique
  Pin(4, Pin.IN, Pin.PULL_UP)                    Entrée avec pull-up interne
  Pin(4, Pin.IN, Pin.PULL_DOWN)                  Entrée avec pull-down interne
  Pin(4, Pin.OPEN_DRAIN)                         Drain ouvert
  Pin(4, Pin.OUT, value=1)                       Init avec valeur 1

  ── LECTURE / ÉCRITURE ────────────────────────────────────────────────────────────
  p = Pin(4, Pin.OUT)
  p.value(1)                                     Met HIGH (3.3V)
  p.value(0)                                     Met LOW (0V)
  p.on()                                         Alias value(1)
  p.off()                                        Alias value(0)
  p.toggle()                                     Inverse l'état
  p.value()                                      Lit l'état (retourne 0 ou 1)
  int(p)                                         Lit l'état en entier

  ── INTERRUPTIONS GPIO ────────────────────────────────────────────────────────────
  p = Pin(4, Pin.IN, Pin.PULL_UP)
  p.irq(trigger=Pin.IRQ_FALLING, handler=cb)    Interrupt sur front descendant
  p.irq(trigger=Pin.IRQ_RISING, handler=cb)     Interrupt sur front montant
  p.irq(trigger=Pin.IRQ_FALLING|Pin.IRQ_RISING) Les deux fronts
  p.irq(handler=None)                            Désactive l'interruption

  def cb(pin):
      print("Interrupt!", pin)

  ── BROCHES SPÉCIALES ESP32-S3 ────────────────────────────────────────────────────
  GPIO0      BOOT button (pull-up interne)
  GPIO3      Strapping pin
  GPIO18,19  USB D-, D+ (USB natif)
  GPIO43,44  UART0 TX, RX (console par défaut)
  GPIO45,46  Strapping pins
  GPIO35-37  PSRAM (si module PSRAM, NE PAS UTILISER)
  GPIO38     RGB LED (NeoPixel sur certains modules)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  MODULE machine  —  PWM                                                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  from machine import Pin, PWM

  pwm = PWM(Pin(4))                              PWM sur GPIO4
  pwm = PWM(Pin(4), freq=1000, duty=512)         Init avec fréq et duty
  pwm.freq(1000)                                 Définit fréquence (Hz)
  pwm.duty(512)                                  Duty cycle 0-1023 (10 bits)
  pwm.duty_u16(32768)                            Duty cycle 0-65535 (16 bits)
  pwm.duty_ns(500000)                            Duty en nanosecondes
  pwm.freq()                                     Lit la fréquence
  pwm.duty()                                     Lit le duty cycle
  pwm.deinit()                                   Libère le canal PWM

  PLAGES VALIDES ESP32-S3 :
    freq      : 1 Hz à 40 MHz
    duty      : 0 à 1023 (résolution 10 bits)
    duty_u16  : 0 à 65535 (résolution 16 bits)

  EXEMPLE LED FADE :
    import time
    pwm = PWM(Pin(4), freq=1000)
    for i in range(0, 1024, 8):
        pwm.duty(i)
        time.sleep_ms(10)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  MODULE machine  —  ADC (Convertisseur Analogique-Numérique)                │
└────────────────────────────────────────────────────────────────────────────────────┘
  from machine import ADC, Pin

  adc = ADC(Pin(1))                              ADC sur GPIO1
  adc.read()                                     Lit 0-4095 (12 bits, défaut)
  adc.read_u16()                                 Lit 0-65535 (16 bits normalisé)
  adc.read_uv()                                  Lit en microvolts (avec calibration)
  adc.atten(ADC.ATTN_0DB)                        Plage 0-1.1V
  adc.atten(ADC.ATTN_2_5DB)                      Plage 0-1.5V
  adc.atten(ADC.ATTN_6DB)                        Plage 0-2.2V
  adc.atten(ADC.ATTN_11DB)                       Plage 0-3.3V (défaut)
  adc.width(ADC.WIDTH_9BIT)                      Résolution 9 bits (0-511)
  adc.width(ADC.WIDTH_10BIT)                     Résolution 10 bits (0-1023)
  adc.width(ADC.WIDTH_11BIT)                     Résolution 11 bits (0-2047)
  adc.width(ADC.WIDTH_12BIT)                     Résolution 12 bits (0-4095, défaut)

  BROCHES ADC ESP32-S3 :
    ADC1 : GPIO1-GPIO10       Utilisables librement
    ADC2 : GPIO11-GPIO20      ATTENTION : non disponible quand WiFi actif

  NOTE : Calibration recommandée via adc.read_uv() plutôt que adc.read()

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  MODULE machine  —  UART                                                     │
└────────────────────────────────────────────────────────────────────────────────────┘
  from machine import UART, Pin

  uart = UART(1, baudrate=9600)                  UART1 avec baud 9600
  uart = UART(1, baudrate=115200, tx=17, rx=18)  Avec broches personnalisées
  uart = UART(1, baudrate=9600, bits=8, parity=None, stop=1)
  uart = UART(2, tx=Pin(17), rx=Pin(18))         Pins objet

  uart.write(b"hello")                           Écrit des bytes
  uart.write("hello")                            Écrit une string
  uart.read()                                    Lit tous les bytes disponibles
  uart.read(10)                                  Lit jusqu'à 10 bytes
  uart.readline()                                Lit jusqu'à '\n'
  uart.readinto(buf)                             Lit dans un buffer existant
  uart.any()                                     Nombre de bytes disponibles
  uart.flush()                                   Vide le buffer d'émission
  uart.deinit()                                  Libère l'UART
  uart.sendbreak()                               Envoie un break signal

  UARTS ESP32-S3 :
    UART0 : TX=GPIO43, RX=GPIO44 (console MicroPython, à éviter)
    UART1 : Broches configurables (GPIO1-GPIO21 recommandés)
    UART2 : Broches configurables

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  MODULE machine  —  I2C                                                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  from machine import I2C, Pin

  i2c = I2C(0, scl=Pin(9), sda=Pin(8))                   I2C0 broches custom
  i2c = I2C(1, scl=Pin(7), sda=Pin(6), freq=400000)      I2C1 400 kHz (fast mode)
  i2c = SoftI2C(scl=Pin(9), sda=Pin(8), freq=100000)     I2C logiciel (any pin)

  i2c.scan()                                     Liste les adresses I2C (0-127)
  i2c.writeto(0x3C, b"\x00\xFF")                 Écrit vers adresse 0x3C
  i2c.readfrom(0x3C, 4)                          Lit 4 bytes depuis 0x3C
  i2c.readfrom_mem(0x3C, 0x00, 2)               Lit 2 bytes au registre 0x00
  i2c.writeto_mem(0x3C, 0x00, b"\xFF")          Écrit au registre 0x00
  i2c.readfrom_mem_into(0x3C, 0x00, buf)        Lit dans un buffer préexistant

  FRÉQUENCES I2C COMMUNES :
    100000    Standard mode (100 kHz)
    400000    Fast mode (400 kHz, recommandé)
    1000000   Fast-plus mode (1 MHz, certains capteurs)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  MODULE machine  —  SPI                                                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  from machine import SPI, SoftSPI, Pin

  spi = SPI(1, baudrate=1000000, polarity=0, phase=0,
            sck=Pin(36), mosi=Pin(35), miso=Pin(37))
  spi = SoftSPI(baudrate=500000, sck=Pin(18), mosi=Pin(23), miso=Pin(19))

  spi.write(b"\x01\x02\x03")                    Envoie des bytes
  spi.read(4)                                    Reçoit 4 bytes (envoie 0x00)
  spi.read(4, 0xFF)                              Reçoit 4 bytes (envoie 0xFF)
  spi.readinto(buf)                              Lit dans buffer existant
  spi.write_readinto(write_buf, read_buf)        Full-duplex
  spi.deinit()                                   Libère le bus SPI

  MODES SPI :
    polarity=0, phase=0   Mode 0 (CPOL=0, CPHA=0) — le plus courant
    polarity=0, phase=1   Mode 1
    polarity=1, phase=0   Mode 2
    polarity=1, phase=1   Mode 3

  AVEC CS MANUEL :
    cs = Pin(5, Pin.OUT, value=1)
    cs.value(0)             # Sélectionne le périphérique
    spi.write(b"\x9F")
    data = spi.read(3)
    cs.value(1)             # Désélectionne

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  MODULE machine  —  TIMER & TEMPS                                            │
└────────────────────────────────────────────────────────────────────────────────────┘
  import time
  from machine import Timer

  ── TEMPS ─────────────────────────────────────────────────────────────────────────
  time.time()                                    Timestamp Unix (secondes)
  time.time_ns()                                 Timestamp en nanosecondes
  time.ticks_ms()                                Millisecondes depuis boot (rollover)
  time.ticks_us()                                Microsecondes depuis boot
  time.ticks_cpu()                               Cycles CPU depuis boot
  time.ticks_diff(t2, t1)                        Différence robuste (gère rollover)
  time.sleep(1)                                  Pause 1 seconde
  time.sleep_ms(100)                             Pause 100 millisecondes
  time.sleep_us(50)                              Pause 50 microsecondes
  time.localtime()                               Temps local structuré (tuple)
  time.mktime((2024,1,1,0,0,0,0,0))             Tuple → timestamp

  ── TIMER MATÉRIEL ────────────────────────────────────────────────────────────────
  tim = Timer(0)                                 Timer 0
  tim.init(period=1000, mode=Timer.PERIODIC, callback=cb)   Toutes les 1s
  tim.init(period=500, mode=Timer.ONE_SHOT, callback=cb)    Une seule fois
  tim.deinit()                                   Arrête le timer

  def cb(timer):
      led.toggle()

  TIMERS VIRTUELS (recommandés pour MicroPython) :
  tim = Timer(-1)                                Timer logiciel
  tim.init(freq=10, mode=Timer.PERIODIC, callback=cb)       10 Hz

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  MODULE machine  —  RTC (Real-Time Clock)                                    │
└────────────────────────────────────────────────────────────────────────────────────┘
  from machine import RTC

  rtc = RTC()
  rtc.datetime()                                 Lit date/heure actuelle
  rtc.datetime((2024, 1, 15, 1, 10, 30, 0, 0)) Définit date/heure
  # Format : (année, mois, jour, weekday, heure, min, sec, subsec)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  MODULE machine  —  WDT (Watchdog Timer)                                     │
└────────────────────────────────────────────────────────────────────────────────────┘
  from machine import WDT

  wdt = WDT(timeout=5000)                        Watchdog 5 secondes
  wdt.feed()                                     Réinitialise le compteur
  # Si wdt.feed() n'est pas appelé avant timeout → RESET automatique

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  MODULE machine  —  RESET & SLEEP                                            │
└────────────────────────────────────────────────────────────────────────────────────┘
  import machine

  machine.reset()                                Redémarre l'ESP32-S3
  machine.soft_reset()                           Soft reset (recharge MicroPython)
  machine.reset_cause()                          Cause du dernier reset
  machine.PWRON_RESET                            Reset par mise sous tension
  machine.HARD_RESET                             Reset matériel
  machine.WDT_RESET                             Reset par watchdog
  machine.DEEPSLEEP_RESET                        Réveil depuis deep sleep
  machine.SOFT_RESET                             Soft reset

  ── MODES VEILLE ──────────────────────────────────────────────────────────────────
  machine.lightsleep(5000)                       Light sleep 5 secondes
  machine.deepsleep(5000)                        Deep sleep 5 secondes
  machine.deepsleep()                            Deep sleep infini (réveil ext.)

  ── RÉVEIL DEEP SLEEP ─────────────────────────────────────────────────────────────
  from machine import Pin
  import esp32

  # Réveil par timer
  machine.deepsleep(10000)                       Réveil dans 10 secondes

  # Réveil par GPIO (ext0)
  wake_pin = Pin(4, Pin.IN)
  esp32.wake_on_ext0(pin=wake_pin, level=esp32.WAKEUP_ALL_LOW)
  machine.deepsleep()

  # Réveil par plusieurs GPIO (ext1)
  esp32.wake_on_ext1(pins=(Pin(4), Pin(5)), level=esp32.WAKEUP_ANY_HIGH)
  machine.deepsleep()

  # Réveil par touche capacitive
  esp32.wake_on_touch(wake=True)
  machine.deepsleep()

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  MODULE machine  —  FRÉQUENCE CPU                                            │
└────────────────────────────────────────────────────────────────────────────────────┘
  import machine

  machine.freq()                                 Lit la fréquence CPU actuelle
  machine.freq(80000000)                         80 MHz (économie d'énergie)
  machine.freq(160000000)                        160 MHz (défaut)
  machine.freq(240000000)                        240 MHz (maximum)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  MODULE machine  —  UNIQUE ID & MémOIRE                                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  import machine, gc

  machine.unique_id()                            ID unique 8 bytes (bytes)
  binascii.hexlify(machine.unique_id())          ID en hex lisible
  machine.mem8[0x3ff00000]                       Lit 1 byte à une adresse
  machine.mem16[0x3ff00000]                      Lit 2 bytes
  machine.mem32[0x3ff00000]                      Lit 4 bytes

  gc.collect()                                   Lance le garbage collector
  gc.mem_free()                                  Mémoire heap libre (bytes)
  gc.mem_alloc()                                 Mémoire heap allouée (bytes)
  import micropython
  micropython.mem_info()                         Info mémoire détaillée
  micropython.stack_use()                        Utilisation de la stack

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  NEOPIXEL / WS2812B  —  LED RGB                                              │
└────────────────────────────────────────────────────────────────────────────────────┘
  from machine import Pin
  import neopixel

  np = neopixel.NeoPixel(Pin(48), 1)             1 LED NeoPixel sur GPIO48
  np = neopixel.NeoPixel(Pin(38), 8)             Bandeau de 8 LEDs
  np[0] = (255, 0, 0)                            Rouge (R, G, B)
  np[0] = (0, 255, 0)                            Vert
  np[0] = (0, 0, 255)                            Bleu
  np[0] = (0, 0, 0)                              Éteint
  np.write()                                     OBLIGATOIRE : envoie les données
  len(np)                                        Nombre de LEDs

  EXEMPLE CHENILLARD :
    import time
    np = neopixel.NeoPixel(Pin(48), 8)
    for i in range(8):
        np.fill((0, 0, 0))
        np[i] = (0, 50, 100)
        np.write()
        time.sleep_ms(100)

  GPIO LED ONBOARD SELON MODULE :
    GPIO48   ESP32-S3-DevKitC-1 (NeoPixel RGB)
    GPIO38   Certains modules avec NeoPixel
    GPIO21   LED simple sur d'autres modules

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  WIFI  —  MODULE network                                                     │
└────────────────────────────────────────────────────────────────────────────────────┘
  import network

  ── MODE STATION (CLIENT) ─────────────────────────────────────────────────────────
  wlan = network.WLAN(network.STA_IF)            Interface station
  wlan.active(True)                              Active le WiFi
  wlan.active(False)                             Désactive le WiFi
  wlan.connect("SSID", "password")              Connexion au réseau
  wlan.disconnect()                              Déconnexion
  wlan.isconnected()                             True si connecté
  wlan.status()                                  État de la connexion
  wlan.ifconfig()                                (IP, masque, gateway, DNS)
  wlan.ifconfig(('192.168.1.50', '255.255.255.0', '192.168.1.1', '8.8.8.8'))
  wlan.scan()                                    Scan des réseaux disponibles
  wlan.config('mac')                             Adresse MAC
  wlan.config(txpower=20)                        Puissance TX (dBm)
  wlan.config(hostname='mon-esp32')             Nom d'hôte DHCP

  ATTENDRE LA CONNEXION :
    import time
    wlan.connect("SSID", "password")
    while not wlan.isconnected():
        time.sleep(0.5)
    print(wlan.ifconfig()[0])

  STATUS CODES :
    network.STAT_IDLE         = 0   En attente
    network.STAT_CONNECTING   = 1   Connexion en cours
    network.STAT_GOT_IP       = 3   Connecté avec IP
    network.STAT_WRONG_PASSWORD      Mauvais mot de passe
    network.STAT_NO_AP_FOUND         AP introuvable
    network.STAT_CONNECT_FAIL        Échec de connexion

  ── MODE ACCESS POINT (AP) ────────────────────────────────────────────────────────
  ap = network.WLAN(network.AP_IF)
  ap.active(True)
  ap.config(essid='ESP32-S3-AP', password='12345678', channel=6)
  ap.config(authmode=network.AUTH_WPA2_PSK)
  ap.ifconfig()                                  IP de l'AP (souvent 192.168.4.1)

  ── MODES D'AUTHENTIFICATION ──────────────────────────────────────────────────────
  network.AUTH_OPEN             Réseau ouvert
  network.AUTH_WEP              WEP (obsolète)
  network.AUTH_WPA_PSK          WPA
  network.AUTH_WPA2_PSK         WPA2 (recommandé)
  network.AUTH_WPA_WPA2_PSK     WPA/WPA2 mixte

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  REQUÊTES HTTP  —  urequests                                                 │
└────────────────────────────────────────────────────────────────────────────────────┘
  import urequests as requests

  r = requests.get("http://example.com")         Requête GET
  r = requests.get("https://api.exemple.com", headers={"Authorization": "Bearer TOKEN"})
  r = requests.post("http://api.com", json={"key": "val"})
  r = requests.post("http://api.com", data="raw=data")
  r = requests.put("http://api.com/1", json={"key": "val"})
  r = requests.delete("http://api.com/1")

  r.status_code                                  Code HTTP (200, 404…)
  r.text                                         Réponse en string
  r.content                                      Réponse en bytes
  r.json()                                       Réponse parsée en dict
  r.headers                                      Headers de la réponse
  r.close()                                      IMPORTANT : libère la connexion

  EXEMPLE COMPLET :
    try:
        r = requests.get("http://worldtimeapi.org/api/ip")
        data = r.json()
        print(data['datetime'])
        r.close()
    except Exception as e:
        print("Erreur:", e)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  SOCKET TCP/UDP                                                              │
└────────────────────────────────────────────────────────────────────────────────────┘
  import socket

  ── CLIENT TCP ────────────────────────────────────────────────────────────────────
  s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
  s.connect(("192.168.1.1", 80))
  s.send(b"GET / HTTP/1.1\r\nHost: example.com\r\n\r\n")
  data = s.recv(1024)
  s.close()

  ── SERVEUR TCP ───────────────────────────────────────────────────────────────────
  s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
  s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
  s.bind(("", 80))
  s.listen(5)
  while True:
      conn, addr = s.accept()
      conn.send(b"HTTP/1.1 200 OK\r\n\r\nHello!")
      conn.close()

  ── UDP ───────────────────────────────────────────────────────────────────────────
  s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
  s.sendto(b"hello", ("192.168.1.255", 5000))   Envoi broadcast UDP
  s.bind(("", 5000))
  data, addr = s.recvfrom(1024)                  Réception UDP
  s.settimeout(5.0)                              Timeout en secondes
  s.setblocking(False)                           Mode non-bloquant

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  MQTT  —  umqtt.simple / umqtt.robust                                        │
└────────────────────────────────────────────────────────────────────────────────────┘
  # Installation : mpremote mip install umqtt.simple
  from umqtt.simple import MQTTClient

  client = MQTTClient("esp32-s3", "broker.local")
  client = MQTTClient("esp32-s3", "192.168.1.10", port=1883,
                       user="user", password="pass", keepalive=60)
  client.connect()                               Connexion au broker
  client.connect(clean_session=False)            Session persistante
  client.disconnect()                            Déconnexion propre
  client.publish("topic/test", "hello")          Publie un message
  client.publish("topic/test", b"data", qos=1)  QoS 1 (au moins une fois)
  client.publish("topic/led", "on", retain=True) Message retenu
  client.subscribe("topic/#")                    Abonnement (wildcard #)
  client.subscribe("home/+/temp")               Wildcard niveau unique
  client.set_callback(on_message)               Définit le callback
  client.check_msg()                             Vérifie les messages (non-bloquant)
  client.wait_msg()                              Attend un message (bloquant)
  client.ping()                                  Keepalive manuel

  CALLBACK :
    def on_message(topic, msg):
        print(topic.decode(), msg.decode())

  EXEMPLE COMPLET :
    client = MQTTClient("esp32", "broker.local")
    client.set_callback(on_message)
    client.connect()
    client.subscribe(b"home/#")
    while True:
        client.check_msg()
        client.publish(b"home/temp", str(read_temp()))
        time.sleep(10)

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  BLUETOOTH BLE  —  aioble / bluetooth                                        │
└────────────────────────────────────────────────────────────────────────────────────┘
  import bluetooth
  from bluetooth import BLE

  ble = BLE()
  ble.active(True)                               Active le BLE
  ble.active(False)                              Désactive le BLE
  ble.config(gap_name="ESP32-S3")               Nom BLE
  ble.config('mac')                             MAC BLE

  ── AIOBLE (RECOMMANDÉ, ASYNC) ────────────────────────────────────────────────────
  # mpremote mip install aioble
  import aioble
  import asyncio

  SERVICE_UUID = bluetooth.UUID("6E400001-B5B3-F393-E0A9-E50E24DCCA9E")  # NUS
  CHAR_UUID    = bluetooth.UUID("6E400003-B5B3-F393-E0A9-E50E24DCCA9E")

  service = aioble.Service(SERVICE_UUID)
  char    = aioble.Characteristic(service, CHAR_UUID, read=True, notify=True)
  aioble.register_services(service)

  async def main():
      while True:
          async with await aioble.advertise(
              250_000, name="ESP32-S3", services=[SERVICE_UUID]
          ) as connection:
              await connection.disconnected()

  asyncio.run(main())

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  SYSTÈME DE FICHIERS  —  os / uos                                            │
└────────────────────────────────────────────────────────────────────────────────────┘
  import os

  os.listdir()                                   Liste le répertoire courant
  os.listdir("/")                                Liste la racine
  os.listdir("/lib")                             Liste /lib
  os.mkdir("/data")                              Crée un répertoire
  os.rmdir("/data")                              Supprime un répertoire vide
  os.remove("/data/file.txt")                    Supprime un fichier
  os.rename("/old.txt", "/new.txt")             Renomme un fichier
  os.stat("/main.py")                            Infos (taille, date…)
  os.statvfs("/")                               Info système de fichiers
  os.getcwd()                                    Répertoire courant
  os.chdir("/lib")                               Change de répertoire
  os.uname()                                     Info système MicroPython

  LIRE / ÉCRIRE DES FICHIERS :
    with open("/data.txt", "w") as f:
        f.write("hello\n")
    with open("/data.txt", "r") as f:
        print(f.read())
    with open("/data.bin", "wb") as f:
        f.write(b"\x00\xFF\xAA")

  ESPACE DISQUE :
    stat = os.statvfs("/")
    free = stat[0] * stat[3]         # block_size * free_blocks
    total = stat[0] * stat[2]        # block_size * total_blocks

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  JSON  —  ujson                                                              │
└────────────────────────────────────────────────────────────────────────────────────┘
  import ujson as json

  json.dumps({"key": 42})                       Dict → string JSON
  json.dumps([1, 2, 3])                          Liste → string JSON
  json.loads('{"key": 42}')                     String JSON → dict
  json.loads(b'{"key": 42}')                    Bytes JSON → dict

  FICHIER JSON :
    with open("config.json", "w") as f:
        f.write(json.dumps({"ssid": "home", "pw": "secret"}))
    with open("config.json") as f:
        cfg = json.loads(f.read())

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  MODULE esp32  —  SPÉCIFIQUE ESP32-S3                                        │
└────────────────────────────────────────────────────────────────────────────────────┘
  import esp32

  esp32.hall_sensor()                           Capteur Hall (ESP32 classique seulement)
  esp32.raw_temperature()                       Température interne brute (Fahrenheit)
  esp32.mcu_temperature()                       Température MCU (celsius, depuis 1.20)
  esp32.NVS("namespace")                        Accès NVS (stockage clé-valeur)
  esp32.Partition.find()                        Liste les partitions flash
  esp32.Partition("factory")                    Partition par nom
  esp32.wake_on_ext0(pin, level)               Config réveil ext0
  esp32.wake_on_ext1(pins, level)              Config réveil ext1
  esp32.wake_on_touch(wake=True)               Config réveil touch

  NVS (Non-Volatile Storage) :
    nvs = esp32.NVS("app_config")
    nvs.set_i32("counter", 42)                  Stocke un entier 32 bits
    nvs.get_i32("counter")                      Lit un entier
    nvs.set_blob("data", b"\x01\x02")           Stocke des bytes
    nvs.get_blob("data", buf, 2)                Lit des bytes dans buf
    nvs.erase_key("counter")                    Supprime une clé
    nvs.commit()                                Sauvegarde les changements

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  ASYNCIO  —  PROGRAMMATION ASYNCHRONE                                        │
└────────────────────────────────────────────────────────────────────────────────────┘
  import asyncio

  ── BASES ─────────────────────────────────────────────────────────────────────────
  asyncio.run(main())                            Lance la boucle principale
  await asyncio.sleep(1)                         Pause non-bloquante 1 seconde
  await asyncio.sleep_ms(100)                   Pause non-bloquante 100 ms
  asyncio.create_task(coro())                   Lance une coroutine en arrière-plan
  asyncio.current_task()                         Tâche courante
  asyncio.cancel()                               Annule une tâche

  ── EXEMPLE MULTI-TÂCHES ──────────────────────────────────────────────────────────
  async def blink(led, delay):
      while True:
          led.toggle()
          await asyncio.sleep_ms(delay)

  async def read_sensor():
      while True:
          print(adc.read())
          await asyncio.sleep(5)

  async def main():
      asyncio.create_task(blink(led, 500))
      asyncio.create_task(read_sensor())
      while True:
          await asyncio.sleep(1)

  asyncio.run(main())

  ── EVENT ─────────────────────────────────────────────────────────────────────────
  ev = asyncio.Event()
  ev.set()                                       Déclenche l'événement
  ev.clear()                                     Réinitialise
  await ev.wait()                                Attend l'événement

  ── QUEUE ─────────────────────────────────────────────────────────────────────────
  q = asyncio.Queue(10)                          File de 10 éléments max
  await q.put(data)                              Ajoute (bloquant si plein)
  data = await q.get()                           Récupère (bloquant si vide)
  q.put_nowait(data)                             Non-bloquant (lève exception si plein)
  q.get_nowait()                                 Non-bloquant (lève exception si vide)
  q.qsize()                                      Nombre d'éléments
  q.empty()                                      True si vide

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  DISPLAY — SSD1306 OLED / ST7789 TFT                                         │
└────────────────────────────────────────────────────────────────────────────────────┘
  ── SSD1306 OLED I2C ──────────────────────────────────────────────────────────────
  # mpremote mip install ssd1306
  from machine import I2C, Pin
  import ssd1306

  i2c = I2C(0, scl=Pin(9), sda=Pin(8))
  oled = ssd1306.SSD1306_I2C(128, 64, i2c)      128x64 pixels

  oled.fill(0)                                   Efface (noir)
  oled.fill(1)                                   Remplit (blanc)
  oled.pixel(x, y, 1)                            Pixel allumé
  oled.text("Hello!", 0, 0)                      Texte à (x=0, y=0)
  oled.text("World", 0, 10, 0)                  Texte noir sur fond blanc
  oled.show()                                    OBLIGATOIRE : affiche le buffer
  oled.hline(0, 32, 128, 1)                     Ligne horizontale
  oled.vline(64, 0, 64, 1)                      Ligne verticale
  oled.line(0, 0, 127, 63, 1)                   Ligne diagonale
  oled.rect(10, 10, 50, 30, 1)                  Rectangle (non rempli)
  oled.fill_rect(10, 10, 50, 30, 1)             Rectangle rempli
  oled.scroll(dx, dy)                            Fait défiler le contenu
  oled.invert(1)                                 Inverse les couleurs
  oled.contrast(255)                             Contraste 0-255
  oled.poweroff()                                Éteint l'écran
  oled.poweron()                                 Allume l'écran

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  CAPTEURS COURANTS                                                           │
└────────────────────────────────────────────────────────────────────────────────────┘
  ── DHT11 / DHT22 (Température + Humidité) ───────────────────────────────────────
  import dht
  from machine import Pin

  d = dht.DHT11(Pin(4))                          DHT11 sur GPIO4
  d = dht.DHT22(Pin(4))                          DHT22 (plus précis)
  d.measure()                                    Lance une mesure (bloquant ~2s DHT11)
  d.temperature()                                Température en °C
  d.humidity()                                   Humidité en %

  ── DS18B20 (Température 1-Wire) ──────────────────────────────────────────────────
  import onewire, ds18x20
  from machine import Pin

  ow = onewire.OneWire(Pin(4))
  ds = ds18x20.DS18X20(ow)
  roms = ds.scan()                               Détecte les capteurs
  ds.convert_temp()                              Lance conversion (~750 ms)
  time.sleep_ms(750)
  temp = ds.read_temp(roms[0])                  Lit la température

  ── HC-SR04 (Ultrason) ────────────────────────────────────────────────────────────
  # mpremote mip install hcsr04
  from hcsr04 import HCSR04

  sensor = HCSR04(trigger_pin=5, echo_pin=18, echo_timeout_us=10000)
  dist_cm = sensor.distance_cm()
  dist_mm = sensor.distance_mm()

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  WEBREPL  —  REPL SANS FIL                                                   │
└────────────────────────────────────────────────────────────────────────────────────┘
  # Depuis le REPL :
  import webrepl_setup                           Wizard d'activation WebREPL
  import webrepl; webrepl.start()               Démarre WebREPL manuellement
  webrepl.start(password='1234')                Avec mot de passe

  # Dans boot.py pour démarrage auto :
  import webrepl
  webrepl.start()

  # Accès depuis navigateur :
  # http://micropython.org/webrepl/
  # ws://192.168.1.X:8266

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  GESTION DES ERREURS & DEBUG                                                 │
└────────────────────────────────────────────────────────────────────────────────────┘
  import sys

  sys.print_exception(e)                         Affiche traceback complet
  sys.exit(0)                                    Quitte (code de sortie)
  sys.path                                       Chemins de recherche modules
  sys.path.append("/lib")                        Ajoute un chemin
  sys.version                                    Version MicroPython
  sys.platform                                   'esp32'
  sys.implementation                             Détails implémentation

  GESTION D'EXCEPTIONS :
    try:
        risky_operation()
    except OSError as e:
        print("Erreur OS:", e.args[0])
    except Exception as e:
        sys.print_exception(e)
    finally:
        cleanup()

  CODES ERREUR OSError COURANTS :
    errno.ENOENT   = 2    Fichier introuvable
    errno.EACCES   = 13   Permission refusée
    errno.EEXIST   = 17   Fichier déjà existant
    errno.ENODEV   = 19   Device introuvable
    errno.ETIMEDOUT = 110 Timeout

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  MODULES STANDARD UTILES                                                     │
└────────────────────────────────────────────────────────────────────────────────────┘
  import struct
  struct.pack(">H", 1024)                        2 bytes big-endian
  struct.pack("<f", 3.14)                        Float little-endian
  struct.unpack(">HH", b"\x00\x01\x00\x02")    Déballe 2 shorts

  import binascii
  binascii.hexlify(b"\xDE\xAD")                 → b'dead'
  binascii.unhexlify("DEAD")                    → b'\xde\xad'
  binascii.b2a_base64(b"hello")                 Encode base64
  binascii.a2b_base64("aGVsbG8=")              Décode base64

  import hashlib
  hashlib.sha256(b"data").digest()              Hash SHA-256 (bytes)

  import ubinascii                              Alias de binascii
  import ure                                    Regex allégé
  ure.match(r"\d+", "123abc")                  Match regex
  ure.search(r"\d+", "abc123")                 Cherche dans la string

  import math
  math.sqrt(2)                                  Racine carrée
  math.sin(math.pi/2)                          Sinus
  math.log(100, 10)                             Logarithme base 10

  import random
  random.random()                               Float entre 0.0 et 1.0
  random.randint(0, 100)                        Entier entre 0 et 100
  random.choice([1, 2, 3])                      Choix aléatoire dans liste
  random.seed(42)                               Graine reproductible

========================================================================================
  AIDE-MÉMOIRE RAPIDE — WORKFLOW TYPE
========================================================================================

  ── PREMIER DÉMARRAGE ESP32-S3 ────────────────────────────────────────────────────
  1. pip install esptool mpremote
  2. esptool.py --chip esp32s3 --port PORT erase_flash
  3. esptool.py --chip esp32s3 --port PORT --baud 460800 write_flash -z 0x0 firmware.bin
  4. mpremote connect PORT repl

  ── WORKFLOW DÉVELOPPEMENT ────────────────────────────────────────────────────────
  mpremote cp main.py :main.py && mpremote reset   Déploie + redémarre
  mpremote run test.py                             Test rapide sans déployer
  mpremote ls && mpremote cat main.py              Inspecte l'ESP

  ── FRÉQUENCES ET COURANT ─────────────────────────────────────────────────────────
    240 MHz  ~80 mA  (performance max)
    160 MHz  ~60 mA  (équilibré, défaut)
     80 MHz  ~40 mA  (économique)
  Light sleep ~2 mA
  Deep sleep  ~20 µA (typique sans périphériques)

  ── LIMITES GPIO ESP32-S3 ─────────────────────────────────────────────────────────
    Tension     : 0V à 3.3V (NE PAS dépasser !)
    Courant max : 40 mA par GPIO, 1.1 A total
    GPIO valides: 0-21, 35-48 (éviter 22-33, 34 absent)
    ADC1        : GPIO1-GPIO10
    ADC2        : GPIO11-GPIO20 (pas pendant WiFi)
    Touch       : GPIO1-GPIO14

========================================================================================
```
