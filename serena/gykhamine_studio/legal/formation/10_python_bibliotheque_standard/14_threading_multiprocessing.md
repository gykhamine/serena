```text
========================================================================================
  BIBLE THREADING & MULTIPROCESSING — RÉFÉRENCE EXHAUSTIVE
  LÉGENDE : [t] = threading | [mp] = multiprocessing | [cf] = concurrent.futures
            [q] = queue | [th] = Thread instance | [p] = Process instance
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [t]  threading — Création et gestion de threads                                   │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lance des tâches en parallèle dans le même processus (même mémoire).
  POURQUOI     : Idéal pour les tâches I/O-bound (réseau, fichiers, BDD).
                 Limité par le GIL pour les tâches CPU-bound.
  CONTEXTE     : Serveurs, téléchargements parallèles, interfaces réactives.

  ── CRÉATION D'UN THREAD ──────────────────────────────────────────────────────────
  FONCTIONS PRINCIPALES :
    import threading

    threading.Thread(target=func)                  Thread ciblant une fonction
    threading.Thread(target=func, args=(a, b))     Avec arguments positionnels
    threading.Thread(target=func, kwargs={"k": v}) Avec arguments nommés
    threading.Thread(target=func, args=(a,), kwargs={"k": v})  Les deux
    threading.Thread(name="MonThread")             Thread nommé
    threading.Thread(daemon=True)                  Thread daemon (meurt avec main)
    threading.Thread(daemon=False)                 Thread non-daemon (défaut)
    threading.Thread(group=None)                   Groupe réservé pour extensions

  ── CONTRÔLE DU THREAD ────────────────────────────────────────────────────────────
    th.start()                                     Démarre le thread
    th.join()                                      Attend la fin du thread (bloque)
    th.join(timeout=5.0)                           Attend au maximum N secondes
    th.is_alive()                                  True si le thread tourne encore
    th.name                                        Nom du thread
    th.name = "NouveauNom"                         Renomme le thread
    th.ident                                       Identifiant entier du thread
    th.native_id                                   ID natif OS du thread
    th.daemon                                      True si daemon
    th.daemon = True                               Passe le thread en daemon

  ── THREAD PAR HÉRITAGE ───────────────────────────────────────────────────────────
    class MonThread(threading.Thread):
        def __init__(self, data):
            super().__init__()
            self.data = data

        def run(self):                             Méthode exécutée dans le thread
            traiter(self.data)

    th = MonThread(data)
    th.start()
    th.join()

  ── FONCTIONS UTILITAIRES ─────────────────────────────────────────────────────────
    threading.current_thread()                     Thread courant
    threading.main_thread()                        Thread principal
    threading.active_count()                       Nombre de threads actifs
    threading.enumerate()                          Liste de tous les threads actifs
    threading.get_ident()                          ID du thread courant
    threading.get_native_id()                      ID natif OS du thread courant
    threading.settrace(func)                       Trace globale pour tous les threads
    threading.setprofile(func)                     Profil global pour tous les threads
    threading.stack_size()                         Taille de la pile des threads
    threading.stack_size(65536)                    Définit la taille de pile

  ── TIMER (thread retardé) ────────────────────────────────────────────────────────
    threading.Timer(delay, func)                   Appelle func après delay secondes
    threading.Timer(5.0, func, args=(a,))          Avec arguments
    timer = threading.Timer(3.0, ma_fonction)
    timer.start()                                  Démarre le compte à rebours
    timer.cancel()                                 Annule si pas encore déclenché
    timer.is_alive()                               True si en attente

  EXEMPLES :
    # Lancer plusieurs téléchargements en parallèle
    threads = [threading.Thread(target=download, args=(url,)) for url in urls]
    for th in threads: th.start()
    for th in threads: th.join()

    # Thread daemon pour tâche de fond
    th = threading.Thread(target=surveiller, daemon=True)
    th.start()
    # Le thread s'arrête automatiquement quand le programme principal se termine


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [t]  threading — Synchronisation : Lock, RLock, Semaphore, Event, Condition       │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Mécanismes pour coordonner l'accès concurrent aux ressources.
  POURQUOI     : Éviter les race conditions et garantir la cohérence des données.
  CONTEXTE     : Compteurs partagés, ressources limitées, signaux entre threads.

  ── LOCK (verrou exclusif) ────────────────────────────────────────────────────────
    lock = threading.Lock()                        Crée un verrou exclusif
    lock.acquire()                                 Acquiert le verrou (bloque si pris)
    lock.acquire(blocking=False)                   Non-bloquant : retourne False si pris
    lock.acquire(timeout=5.0)                      Attente limitée
    lock.release()                                 Libère le verrou
    lock.locked()                                  True si le verrou est acquis

    # Toujours utiliser with (plus sûr) :
    with lock:
        ressource_partagee += 1

  ── RLOCK (verrou réentrant) ──────────────────────────────────────────────────────
    rlock = threading.RLock()                      Verrou réacquérable par le même thread
    rlock.acquire()                                Acquiert (ou incrémente le compteur)
    rlock.release()                                Décrémente le compteur
    # Le verrou est libéré quand le compteur revient à 0
    with rlock:
        with rlock:                                OK : même thread peut réacquérir
            traitement_imbrique()

  ── SEMAPHORE ─────────────────────────────────────────────────────────────────────
    sem = threading.Semaphore(N)                   Sémaphore : N accès simultanés max
    sem = threading.Semaphore(1)                   Équivalent à un Lock
    sem = threading.BoundedSemaphore(N)            Sémaphore borné (interdit release > N)
    sem.acquire()                                  Décremente le compteur (bloque si 0)
    sem.acquire(blocking=False)                    Non-bloquant
    sem.acquire(timeout=3.0)                       Avec timeout
    sem.release()                                  Incrémente le compteur
    with sem:
        acceder_ressource_limitee()

  EXEMPLES (Semaphore) :
    # Limiter à 5 connexions simultanées
    sem = threading.Semaphore(5)
    def requete(url):
        with sem:
            response = requests.get(url)
    threads = [threading.Thread(target=requete, args=(u,)) for u in urls]
    for th in threads: th.start()
    for th in threads: th.join()

  ── EVENT (signal entre threads) ──────────────────────────────────────────────────
    event = threading.Event()                      Crée un signal partagé
    event.set()                                    Active le signal (flag = True)
    event.clear()                                  Réinitialise le signal (flag = False)
    event.is_set()                                 True si activé
    event.wait()                                   Attend que le signal soit activé
    event.wait(timeout=5.0)                        Attend avec timeout (retourne bool)

  EXEMPLES (Event) :
    pret = threading.Event()

    def producteur():
        données = charger()
        pret.set()                                 # Signale que les données sont prêtes

    def consommateur():
        pret.wait()                                # Attend le signal
        utiliser(données)

  ── CONDITION ─────────────────────────────────────────────────────────────────────
    cond = threading.Condition()                   Crée une condition (avec Lock interne)
    cond = threading.Condition(lock)               Crée avec un Lock existant
    cond.acquire()                                 Acquiert le verrou sous-jacent
    cond.release()                                 Libère le verrou sous-jacent
    cond.wait()                                    Libère le lock et attend notify()
    cond.wait(timeout=5.0)                         Attend avec timeout
    cond.wait_for(predicate)                       Attend jusqu'à ce que predicate() soit True
    cond.wait_for(predicate, timeout=5.0)          Avec timeout
    cond.notify()                                  Réveille un thread en attente
    cond.notify_all()                              Réveille tous les threads en attente
    cond.notify(n=3)                               Réveille N threads en attente

  EXEMPLES (Condition) :
    buffer = []
    cond = threading.Condition()

    def producteur():
        with cond:
            buffer.append(donnée)
            cond.notify()                          # Réveille le consommateur

    def consommateur():
        with cond:
            cond.wait_for(lambda: len(buffer) > 0)
            item = buffer.pop()

  ── BARRIER (synchronisation à un point de rendez-vous) ──────────────────────────
    barrier = threading.Barrier(N)                 Barrière pour N threads
    barrier = threading.Barrier(N, action=func)    Appelle func avant de libérer
    barrier = threading.Barrier(N, timeout=10.0)   Avec timeout
    barrier.wait()                                 Attend que N threads arrivent
    barrier.wait(timeout=5.0)                      Avec timeout individuel
    barrier.reset()                                Réinitialise la barrière
    barrier.abort()                                Abandonne (lève BrokenBarrierError)
    barrier.parties                                Nombre de threads attendus
    barrier.n_waiting                              Nombre de threads en attente
    barrier.broken                                 True si la barrière est cassée

  EXEMPLES (Barrier) :
    # Tous les threads attendent que tout le monde soit prêt avant de continuer
    barrier = threading.Barrier(5)
    def worker(i):
        preparer(i)
        barrier.wait()                             # Pause jusqu'à ce que les 5 soient là
        executer(i)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [t]  threading — Thread-local storage                                             │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Données privées à chaque thread, non partagées.
  POURQUOI     : Stocker un état propre à chaque thread (connexion BDD, session...).
  CONTEXTE     : Serveurs web, pools de connexions par thread.

    local = threading.local()                      Crée un objet local au thread
    local.attr = valeur                            Attribue une valeur (privée au thread)
    local.attr                                     Lit la valeur (propre au thread courant)
    getattr(local, "attr", défaut)                 Lit avec valeur par défaut

  EXEMPLES :
    local_data = threading.local()

    def init_connexion():
        local_data.conn = db.connect()             # Connexion privée à ce thread

    def traitement():
        local_data.conn.execute(...)               # Chaque thread a sa propre connexion


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [q]  queue — Files thread-safe pour communication inter-threads                   │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Files FIFO/LIFO/priorité thread-safe pour échanges entre threads.
  POURQUOI     : Méthode recommandée pour passer des données entre threads sans lock.
  CONTEXTE     : Patron producteur/consommateur, pipelines de traitement.

  ── CRÉATION ──────────────────────────────────────────────────────────────────────
    import queue

    q = queue.Queue()                              File FIFO (premier entré, premier sorti)
    q = queue.Queue(maxsize=100)                   File bornée (bloque si pleine)
    q = queue.LifoQueue()                          Pile LIFO (dernier entré, premier sorti)
    q = queue.LifoQueue(maxsize=50)                Pile bornée
    q = queue.PriorityQueue()                      File par priorité (plus petit = premier)
    q = queue.PriorityQueue(maxsize=200)           File priorité bornée
    q = queue.SimpleQueue()                        File FIFO simple, sans timeout ni maxsize

  ── OPÉRATIONS ────────────────────────────────────────────────────────────────────
    q.put(item)                                    Ajoute un élément (bloque si pleine)
    q.put(item, block=True)                        Bloquant (défaut)
    q.put(item, block=False)                       Non-bloquant (lève Full si pleine)
    q.put(item, timeout=3.0)                       Attend max N secondes
    q.put_nowait(item)                             Équivalent à put(block=False)

    q.get()                                        Retire un élément (bloque si vide)
    q.get(block=True)                              Bloquant (défaut)
    q.get(block=False)                             Non-bloquant (lève Empty si vide)
    q.get(timeout=5.0)                             Attend max N secondes
    q.get_nowait()                                 Équivalent à get(block=False)

    q.task_done()                                  Signale que le get() est traité
    q.join()                                       Attend que tous les items soient traités

    q.empty()                                      True si la file est vide (approximatif)
    q.full()                                       True si la file est pleine (approximatif)
    q.qsize()                                      Nombre d'éléments (approximatif)

  ── UTILISATION AVEC SENTINEL ─────────────────────────────────────────────────────
    SENTINEL = None                                Signal d'arrêt pour les consommateurs

    def producteur(q):
        for item in source:
            q.put(item)
        q.put(SENTINEL)                            # Signal de fin

    def consommateur(q):
        while True:
            item = q.get()
            if item is SENTINEL:
                break
            traiter(item)

  EXEMPLES (Patron producteur/consommateur) :
    q = queue.Queue(maxsize=10)

    def producteur():
        for url in urls:
            q.put(url)
        q.put(None)                                # Sentinel

    def consommateur():
        while True:
            url = q.get()
            if url is None:
                q.task_done()
                break
            télécharger(url)
            q.task_done()

    t_prod = threading.Thread(target=producteur)
    t_cons = threading.Thread(target=consommateur)
    t_prod.start(); t_cons.start()
    q.join()                                       # Attend que tout soit traité

  EXEMPLES (PriorityQueue) :
    pq = queue.PriorityQueue()
    pq.put((1, "haute priorité"))
    pq.put((3, "basse priorité"))
    pq.put((2, "priorité moyenne"))
    priorité, item = pq.get()                      # Retourne (1, "haute priorité")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  multiprocessing — Création et gestion de processus                          │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Lance des tâches dans des processus séparés (mémoires indépendantes).
  POURQUOI     : Contourne le GIL Python. Idéal pour les tâches CPU-bound.
  CONTEXTE     : Calculs intensifs, traitement d'images, machine learning, encodage.

  ── CRÉATION D'UN PROCESSUS ───────────────────────────────────────────────────────
    import multiprocessing as mp

    p = mp.Process(target=func)                    Processus ciblant une fonction
    p = mp.Process(target=func, args=(a, b))       Avec arguments positionnels
    p = mp.Process(target=func, kwargs={"k": v})   Avec arguments nommés
    p = mp.Process(name="MonProcessus")            Processus nommé
    p = mp.Process(daemon=True)                    Daemon (meurt avec le parent)
    p = mp.Process(daemon=False)                   Non-daemon (défaut)

  ── CONTEXTE DE DÉMARRAGE ─────────────────────────────────────────────────────────
    mp.set_start_method("spawn")                   Nouveau interpréteur (Windows/macOS)
    mp.set_start_method("fork")                    Fork du processus parent (Linux)
    mp.set_start_method("forkserver")              Via un serveur dédié (Linux/macOS)

    ctx = mp.get_context("spawn")                  Contexte sans changer le global
    p = ctx.Process(target=func)                   Processus dans ce contexte
    ctx.Queue()                                    File dans ce contexte
    ctx.Pipe()                                     Pipe dans ce contexte

    mp.get_start_method()                          Méthode courante

  ── CONTRÔLE DU PROCESSUS ─────────────────────────────────────────────────────────
    p.start()                                      Démarre le processus
    p.join()                                       Attend la fin (bloque)
    p.join(timeout=5.0)                            Attend au maximum N secondes
    p.terminate()                                  Envoie SIGTERM
    p.kill()                                       Envoie SIGKILL (Unix) / TerminateProcess (Win)
    p.close()                                      Libère les ressources (process terminé)
    p.is_alive()                                   True si le processus tourne
    p.exitcode                                     Code de sortie (None si en cours)
    p.pid                                          PID du processus
    p.name                                         Nom du processus
    p.daemon                                       True si daemon
    p.authkey                                      Clé d'authentification (bytes)
    p.sentinel                                     FD utilisable avec select()

  ── PROCESSUS PAR HÉRITAGE ────────────────────────────────────────────────────────
    class MonProcessus(mp.Process):
        def __init__(self, données):
            super().__init__()
            self.données = données

        def run(self):                             Méthode exécutée dans le processus
            traiter(self.données)

    p = MonProcessus(données)
    p.start()
    p.join()

  ── FONCTIONS UTILITAIRES ─────────────────────────────────────────────────────────
    mp.current_process()                           Processus courant
    mp.parent_process()                            Processus parent
    mp.active_children()                           Liste des processus enfants actifs
    mp.cpu_count()                                 Nombre de CPU logiques disponibles
    os.getpid()                                    PID du processus courant
    os.getppid()                                   PID du processus parent

  ── POINT D'ENTRÉE OBLIGATOIRE (Windows/spawn) ────────────────────────────────────
    if __name__ == "__main__":                     TOUJOURS protéger sur Windows
        p = mp.Process(target=func)
        p.start()
        p.join()

  EXEMPLES :
    import multiprocessing as mp

    def calculer(n):
        return sum(range(n))

    if __name__ == "__main__":
        processus = [mp.Process(target=calculer, args=(10**7,)) for _ in range(4)]
        for p in processus: p.start()
        for p in processus: p.join()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  multiprocessing — Pool de processus                                         │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Pool de workers réutilisables pour distribuer des tâches.
  POURQUOI     : Plus efficace que créer un processus par tâche.
                 Interface de haut niveau : map, starmap, apply_async...
  CONTEXTE     : Traitement batch, calcul parallèle sur collections.

  ── CRÉATION DU POOL ──────────────────────────────────────────────────────────────
    pool = mp.Pool()                               Pool avec mp.cpu_count() workers
    pool = mp.Pool(processes=4)                    Pool de 4 workers
    pool = mp.Pool(processes=8, maxtasksperchild=100) Worker recyclé après 100 tâches
    pool = mp.Pool(initializer=init_func)          Initialise chaque worker
    pool = mp.Pool(initializer=init_func, initargs=(arg,)) Avec arguments
    pool = mp.Pool(context=ctx)                    Pool dans un contexte spécifique

    # Toujours utiliser with (assure la fermeture) :
    with mp.Pool(4) as pool:
        résultats = pool.map(func, données)

  ── MÉTHODES SYNCHRONES (bloquantes) ─────────────────────────────────────────────
    pool.map(func, iterable)                       Applique func à chaque élément
    pool.map(func, iterable, chunksize=100)        Par blocs pour efficacité
    pool.starmap(func, [(a1,b1),(a2,b2)])          Comme map, décompacte les tuples
    pool.starmap(func, iterable, chunksize=50)     Par blocs
    pool.apply(func, args=(a, b))                  Appel unique (bloquant)
    pool.apply(func, args=(a,), kwds={"k": v})     Avec kwargs
    pool.imap(func, iterable)                      Itérateur lazy (mémoire économique)
    pool.imap(func, iterable, chunksize=10)        Par blocs
    pool.imap_unordered(func, iterable)            Résultats dans l'ordre d'arrivée
    pool.imap_unordered(func, iterable, chunksize=10) Par blocs

  ── MÉTHODES ASYNCHRONES (non-bloquantes) ────────────────────────────────────────
    res = pool.apply_async(func, args=(a,))        Appel unique asynchrone
    res = pool.apply_async(func, args=(a,), callback=cb)    Callback à la fin
    res = pool.apply_async(func, args=(a,), error_callback=ecb) Callback erreur
    res.get()                                      Attend et retourne le résultat
    res.get(timeout=5.0)                           Avec timeout
    res.ready()                                    True si terminé
    res.successful()                               True si terminé sans exception
    res.wait(timeout=5.0)                          Attend la fin

    res = pool.map_async(func, iterable)           map asynchrone
    res = pool.map_async(func, iterable, callback=cb) Avec callback
    res = pool.starmap_async(func, [(a,b),(c,d)]) starmap asynchrone
    res.get()                                      Attend et retourne la liste

  ── FERMETURE DU POOL ─────────────────────────────────────────────────────────────
    pool.close()                                   Interdit de nouvelles tâches
    pool.join()                                    Attend la fin de toutes les tâches
    pool.terminate()                               Arrêt immédiat (sans attendre)

    # Ordre recommandé sans context manager :
    pool.close()
    pool.join()

  EXEMPLES :
    import multiprocessing as mp

    def traiter(x):
        return x ** 2

    if __name__ == "__main__":
        données = list(range(1000))

        with mp.Pool(4) as pool:
            résultats = pool.map(traiter, données)

        # starmap pour fonctions multi-arguments
        paires = [(a, b) for a, b in zip(range(10), range(10, 20))]
        with mp.Pool() as pool:
            résultats = pool.starmap(lambda a, b: a + b, paires)

        # imap pour grandes collections (mémoire réduite)
        with mp.Pool(4) as pool:
            for résultat in pool.imap(traiter, range(10**6), chunksize=1000):
                sauvegarder(résultat)

        # apply_async avec callback
        résultats = []
        with mp.Pool(4) as pool:
            for item in données:
                pool.apply_async(traiter, args=(item,),
                                 callback=résultats.append,
                                 error_callback=print)
            pool.close()
            pool.join()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  multiprocessing — Communication inter-processus : Queue et Pipe             │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Échange de données entre processus séparés.
  POURQUOI     : Les processus n'ont pas de mémoire partagée : il faut des canaux.
  CONTEXTE     : Pipelines de traitement, résultats collectés depuis des workers.

  ── QUEUE (file multi-processus) ──────────────────────────────────────────────────
    q = mp.Queue()                                 File FIFO multi-processus
    q = mp.Queue(maxsize=100)                      File bornée
    q = mp.JoinableQueue()                         File avec task_done() et join()
    q = mp.SimpleQueue()                           Version simplifiée

    q.put(item)                                    Ajoute un élément
    q.put(item, block=True, timeout=3.0)           Avec options
    q.put_nowait(item)                             Non-bloquant
    q.get()                                        Retire un élément (bloque si vide)
    q.get(block=True, timeout=5.0)                 Avec timeout
    q.get_nowait()                                 Non-bloquant
    q.empty()                                      True si vide (peu fiable)
    q.full()                                       True si pleine
    q.qsize()                                      Taille approximative
    q.close()                                      Ferme la queue dans ce processus
    q.join_thread()                                Attend le thread d'envoi interne
    q.cancel_join_thread()                         Annule join_thread() au exit

    # JoinableQueue
    q.task_done()                                  Item traité
    q.join()                                       Attend que tous les items soient traités

  ── PIPE (canal bidirectionnel) ───────────────────────────────────────────────────
    conn1, conn2 = mp.Pipe()                       Pipe bidirectionnel (défaut)
    conn1, conn2 = mp.Pipe(duplex=True)            Bidirectionnel (défaut)
    conn1, conn2 = mp.Pipe(duplex=False)           Unidirectionnel : conn1=lecture, conn2=écriture

    conn.send(obj)                                 Envoie un objet (sérialisé par pickle)
    conn.recv()                                    Reçoit un objet (bloque si rien)
    conn.send_bytes(data)                          Envoie des bytes bruts
    conn.recv_bytes()                              Reçoit des bytes bruts
    conn.recv_bytes(maxlength=4096)                Avec taille maximale
    conn.recv_bytes_into(buffer)                   Reçoit dans un buffer existant
    conn.poll()                                    True si des données sont disponibles
    conn.poll(timeout=5.0)                         Attente max N secondes
    conn.poll(timeout=None)                        Attend indéfiniment
    conn.close()                                   Ferme la connexion
    conn.fileno()                                  Descripteur de fichier (select/poll)
    conn.closed                                    True si fermé
    conn.readable                                  True si lecture possible
    conn.writable                                  True si écriture possible

  EXEMPLES (Queue) :
    def worker(q):
        while True:
            item = q.get()
            if item is None:
                break
            q.put(traiter(item))                   # Résultat dans une autre queue

    if __name__ == "__main__":
        entrée = mp.Queue()
        sortie = mp.Queue()
        p = mp.Process(target=worker, args=(entrée,))
        p.start()
        entrée.put(données)
        entrée.put(None)
        résultat = sortie.get()
        p.join()

  EXEMPLES (Pipe) :
    def worker(conn):
        données = conn.recv()
        conn.send(traiter(données))
        conn.close()

    if __name__ == "__main__":
        parent_conn, enfant_conn = mp.Pipe()
        p = mp.Process(target=worker, args=(enfant_conn,))
        p.start()
        parent_conn.send(mes_données)
        résultat = parent_conn.recv()
        p.join()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  multiprocessing — Mémoire partagée : Value, Array, SharedMemory             │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Partage efficace de données entre processus sans copie.
  POURQUOI     : Évite la sérialisation coûteuse pour les grandes structures.
  CONTEXTE     : Tableaux numpy partagés, compteurs atomiques, buffers partagés.

  ── VALUE (scalaire partagé) ──────────────────────────────────────────────────────
    val = mp.Value("i", 0)                         Entier partagé initialisé à 0
    val = mp.Value("d", 0.0)                       Double partagé
    val = mp.Value("b", False)                     Booléen partagé
    val = mp.Value(ctypes.c_int, 42)               Via ctypes explicite
    val = mp.Value("i", 0, lock=True)              Avec verrou automatique (défaut)
    val = mp.Value("i", 0, lock=False)             Sans verrou (danger)

    val.value                                      Lit la valeur
    val.value = 42                                 Écrit la valeur
    val.get_lock()                                 Retourne le verrou associé

    with val.get_lock():                           Modification atomique
        val.value += 1

  ── ARRAY (tableau partagé) ───────────────────────────────────────────────────────
    arr = mp.Array("i", 10)                        Tableau de 10 entiers (init à 0)
    arr = mp.Array("d", [1.0, 2.0, 3.0])          Tableau de doubles depuis liste
    arr = mp.Array("c", b"hello")                  Tableau de bytes
    arr = mp.Array("i", 10, lock=True)             Avec verrou (défaut)
    arr = mp.Array("i", 10, lock=False)            Sans verrou

    arr[0]                                         Lit l'élément 0
    arr[0] = 42                                    Écrit l'élément 0
    arr[:]                                         Copie comme liste Python
    len(arr)                                       Longueur du tableau
    list(arr)                                      Convertit en liste

  ── CODES DE TYPE CTYPES ──────────────────────────────────────────────────────────
    "b"  → ctypes.c_byte          (entier signé 1 octet)
    "B"  → ctypes.c_ubyte         (entier non signé 1 octet)
    "h"  → ctypes.c_short         (entier signé 2 octets)
    "H"  → ctypes.c_ushort        (entier non signé 2 octets)
    "i"  → ctypes.c_int           (entier signé 4 octets)
    "I"  → ctypes.c_uint          (entier non signé 4 octets)
    "l"  → ctypes.c_long          (entier signé 4-8 octets)
    "L"  → ctypes.c_ulong         (entier non signé 4-8 octets)
    "q"  → ctypes.c_longlong      (entier signé 8 octets)
    "Q"  → ctypes.c_ulonglong     (entier non signé 8 octets)
    "f"  → ctypes.c_float         (flottant 4 octets)
    "d"  → ctypes.c_double        (flottant 8 octets)
    "c"  → ctypes.c_char          (caractère 1 octet)

  ── SHAREDMEMORY (bloc de mémoire partagé brut) ───────────────────────────────────
    from multiprocessing import shared_memory

    shm = shared_memory.SharedMemory(create=True, size=4096)   Crée un bloc
    shm = shared_memory.SharedMemory(name="mon_bloc")           Ouvre un existant
    shm.name                                       Nom unique pour le partager
    shm.size                                       Taille en octets
    shm.buf                                        Memoryview : accès direct
    shm.close()                                    Ferme l'accès (ne détruit pas)
    shm.unlink()                                   Détruit le bloc mémoire

    # Avec numpy
    import numpy as np
    shm = shared_memory.SharedMemory(create=True, size=arr.nbytes)
    arr_partagé = np.ndarray(arr.shape, dtype=arr.dtype, buffer=shm.buf)
    arr_partagé[:] = arr[:]                        Copie les données

  ── SHAREABLELLIST ────────────────────────────────────────────────────────────────
    sl = shared_memory.ShareableList([1, "a", True, 3.14])  Liste partagée
    sl = shared_memory.ShareableList(name="ma_liste")       Ouvre une existante
    sl[0]                                          Lit l'élément 0
    sl[0] = 42                                     Modifie l'élément 0
    len(sl)                                        Longueur
    list(sl)                                       Convertit en liste
    sl.shm.close()                                 Ferme
    sl.shm.unlink()                                Détruit

  EXEMPLES (Value + Array) :
    def incrementer(val, arr, n):
        for i in range(n):
            with val.get_lock():
                val.value += 1
            arr[i % len(arr)] = i

    if __name__ == "__main__":
        compteur = mp.Value("i", 0)
        tableau  = mp.Array("d", 10)
        processus = [mp.Process(target=incrementer, args=(compteur, tableau, 1000))
                     for _ in range(4)]
        for p in processus: p.start()
        for p in processus: p.join()
        print(compteur.value)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  multiprocessing — Synchronisation inter-processus                           │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Équivalents multiprocessus des primitives threading.
  POURQUOI     : Coordonner des processus séparés (pas de Lock threading entre eux).
  CONTEXTE     : Accès exclusif à des ressources partagées entre processus.

  ── LOCK ──────────────────────────────────────────────────────────────────────────
    lock = mp.Lock()                               Verrou exclusif inter-processus
    lock.acquire()                                 Acquiert
    lock.acquire(block=True, timeout=5.0)          Avec timeout
    lock.release()                                 Libère
    with lock:
        modifier_ressource()

  ── RLOCK ─────────────────────────────────────────────────────────────────────────
    rlock = mp.RLock()                             Verrou réentrant inter-processus
    with rlock:
        with rlock:                                OK : même processus peut réacquérir
            action()

  ── SEMAPHORE ─────────────────────────────────────────────────────────────────────
    sem = mp.Semaphore(N)                          N accès simultanés max
    sem = mp.BoundedSemaphore(N)                   Sémaphore borné
    sem.acquire()
    sem.release()
    with sem:
        acceder()

  ── EVENT ─────────────────────────────────────────────────────────────────────────
    event = mp.Event()                             Signal inter-processus
    event.set()                                    Active
    event.clear()                                  Désactive
    event.is_set()                                 État
    event.wait()                                   Attend l'activation
    event.wait(timeout=5.0)                        Avec timeout

  ── CONDITION ─────────────────────────────────────────────────────────────────────
    cond = mp.Condition()                          Condition inter-processus
    cond = mp.Condition(lock)                      Avec lock existant
    cond.acquire()
    cond.release()
    cond.wait()
    cond.wait(timeout=5.0)
    cond.notify()
    cond.notify_all()
    with cond:
        cond.wait_for(predicate)

  ── BARRIER ───────────────────────────────────────────────────────────────────────
    barrier = mp.Barrier(N)                        Barrière pour N processus
    barrier.wait()                                 Attend que N processus arrivent
    barrier.reset()
    barrier.abort()
    barrier.parties
    barrier.n_waiting


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [mp]  multiprocessing — Manager (objets partagés haute niveau)                    │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Objets Python standards (list, dict, Queue...) partagés entre processus
                 via un processus serveur géré par Manager.
  POURQUOI     : Plus flexible que Value/Array, supporte dict, list, et objets custom.
  CONTEXTE     : Partage d'état complexe, résultats agrégés de workers.

    with mp.Manager() as manager:
        d = manager.dict()                         Dict partagé entre processus
        l = manager.list()                         Liste partagée
        q = manager.Queue()                        Queue partagée
        q = manager.Queue(maxsize=100)             Queue bornée
        val = manager.Value("i", 0)                Valeur partagée
        arr = manager.Array("d", 10)               Tableau partagé
        lock = manager.Lock()                      Lock partagé
        rlock = manager.RLock()                    RLock partagé
        event = manager.Event()                    Event partagé
        cond = manager.Condition()                 Condition partagée
        sem = manager.Semaphore(N)                 Sémaphore partagé
        barrier = manager.Barrier(N)               Barrière partagée
        ns = manager.Namespace()                   Namespace partagé

    # Gestionnaire manuel (sans context manager)
    manager = mp.Manager()
    d = manager.dict()
    manager.start()
    # ... utilisation ...
    manager.shutdown()

    # Namespace
    ns = manager.Namespace()
    ns.x = 10                                      Attribut partagé
    ns.résultat = []                               Attention : remplacer, pas muter

    # Manager personnalisé
    from multiprocessing.managers import BaseManager

    class MonManager(BaseManager):
        pass

    MonManager.register("MaClasse", MaClasse)

    with MonManager() as manager:
        obj = manager.MaClasse()

  EXEMPLES :
    def worker(d, l, i):
        d[i] = i ** 2
        l.append(i)

    if __name__ == "__main__":
        with mp.Manager() as manager:
            d = manager.dict()
            l = manager.list()
            processus = [mp.Process(target=worker, args=(d, l, i)) for i in range(10)]
            for p in processus: p.start()
            for p in processus: p.join()
            print(dict(d))
            print(list(l))


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [cf]  concurrent.futures — ThreadPoolExecutor et ProcessPoolExecutor              │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Interface haut niveau unifiée pour threads et processus.
  POURQUOI     : API moderne, plus simple que threading/multiprocessing directement.
                 Gestion automatique des workers, des exceptions et des résultats.
  CONTEXTE     : Tâches parallèles avec résultats, pipelines asynchrones modernes.

  ── THREADPOOLEXECUTOR ────────────────────────────────────────────────────────────
    from concurrent.futures import ThreadPoolExecutor

    executor = ThreadPoolExecutor()                Nombre de workers auto (CPU × 5)
    executor = ThreadPoolExecutor(max_workers=10)  Nombre de workers fixé
    executor = ThreadPoolExecutor(max_workers=10,
                                  thread_name_prefix="Worker") Préfixe de nom
    executor = ThreadPoolExecutor(initializer=init_func)        Initialise les workers
    executor = ThreadPoolExecutor(initializer=init_func,
                                  initargs=(arg,))             Avec arguments

    # Context manager (recommandé)
    with ThreadPoolExecutor(max_workers=5) as executor:
        future = executor.submit(func, arg1, arg2)
        résultats = list(executor.map(func, iterable))

  ── PROCESSPOOLEXECUTOR ────────────────────────────────────────────────────────────
    from concurrent.futures import ProcessPoolExecutor

    executor = ProcessPoolExecutor()               Nombre de workers = cpu_count()
    executor = ProcessPoolExecutor(max_workers=4)  Workers fixés
    executor = ProcessPoolExecutor(max_workers=4,
                                   mp_context=mp.get_context("spawn"))  Contexte
    executor = ProcessPoolExecutor(initializer=init_func)
    executor = ProcessPoolExecutor(initializer=init_func, initargs=(arg,))
    executor = ProcessPoolExecutor(max_tasks_per_child=100)   Workers recyclés

    with ProcessPoolExecutor(max_workers=4) as executor:
        résultats = list(executor.map(func, données))

  ── SOUMISSION DE TÂCHES ─────────────────────────────────────────────────────────
    future = executor.submit(func)                 Soumet une tâche sans argument
    future = executor.submit(func, arg1, arg2)     Avec arguments positionnels
    future = executor.submit(func, key=val)        Avec arguments nommés
    future = executor.submit(func, a, b, key=val)  Mixte

    résultats = executor.map(func, iterable)       Comme map() : retourne itérateur
    résultats = executor.map(func, it1, it2)       Zip de deux itérables
    résultats = executor.map(func, iterable, timeout=30)    Timeout total
    résultats = executor.map(func, iterable, chunksize=100) Par blocs (ProcessPool)
    list(résultats)                                Matérialise les résultats

    executor.shutdown()                            Attend la fin et libère
    executor.shutdown(wait=True)                   Attend (défaut)
    executor.shutdown(wait=False)                  N'attend pas
    executor.shutdown(cancel_futures=True)         Annule les futures non démarrées

  ── OBJET FUTURE ──────────────────────────────────────────────────────────────────
    future.result()                                Attend et retourne le résultat
    future.result(timeout=5.0)                     Avec timeout (lève TimeoutError)
    future.exception()                             Retourne l'exception ou None
    future.exception(timeout=5.0)                  Avec timeout
    future.cancel()                                Annule si pas encore démarré
    future.cancelled()                             True si annulé
    future.running()                               True si en cours
    future.done()                                  True si terminé (succès ou erreur)
    future.add_done_callback(func)                 Callback appelé à la fin

  ── ATTENTE DE FUTURES MULTIPLES ─────────────────────────────────────────────────
    from concurrent.futures import wait, as_completed, FIRST_COMPLETED, ALL_COMPLETED

    done, not_done = wait(futures)                 Attend toutes les futures
    done, not_done = wait(futures, timeout=10.0)   Avec timeout
    done, not_done = wait(futures, return_when=ALL_COMPLETED)   Toutes terminées
    done, not_done = wait(futures, return_when=FIRST_COMPLETED) Premier terminé
    done, not_done = wait(futures, return_when=FIRST_EXCEPTION) Première exception

    for future in as_completed(futures):           Itère dans l'ordre d'arrivée
        résultat = future.result()

    for future in as_completed(futures, timeout=30.0):  Avec timeout global
        résultat = future.result()

  EXEMPLES :
    from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed

    # ThreadPoolExecutor — I/O-bound (réseau)
    def télécharger(url):
        return requests.get(url).text

    with ThreadPoolExecutor(max_workers=20) as executor:
        futures = {executor.submit(télécharger, url): url for url in urls}
        for future in as_completed(futures):
            url = futures[future]
            try:
                contenu = future.result()
            except Exception as e:
                print(f"Erreur pour {url}: {e}")

    # ProcessPoolExecutor — CPU-bound (calcul)
    def factorielle(n):
        résultat = 1
        for i in range(2, n+1):
            résultat *= i
        return résultat

    if __name__ == "__main__":
        nombres = [10000, 20000, 30000, 40000]
        with ProcessPoolExecutor() as executor:
            résultats = list(executor.map(factorielle, nombres))

    # map avec chunksize (ProcessPoolExecutor)
    if __name__ == "__main__":
        with ProcessPoolExecutor(max_workers=4) as executor:
            résultats = list(executor.map(traiter, range(10**6), chunksize=1000))


┌────────────────────────────────────────────────────────────────────────────────────┐
│  Patterns et bonnes pratiques                                                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Recettes courantes, pièges fréquents et recommandations d'usage.
  POURQUOI     : Le parallélisme a des subtilités ; ces patterns évitent les erreurs.
  CONTEXTE     : Architecture de code parallèle robuste et maintenable.

  ── CHOISIR LE BON OUTIL ─────────────────────────────────────────────────────────
    TÂCHE I/O-BOUND  (réseau, fichiers, BDD, API)
      → threading.Thread ou ThreadPoolExecutor
      → Le GIL est libéré pendant les opérations I/O
      → Nombre de workers : 10×cpu ou plus selon la latence

    TÂCHE CPU-BOUND (calcul intensif, traitement de données)
      → multiprocessing.Pool ou ProcessPoolExecutor
      → Contourne le GIL via des processus séparés
      → Nombre de workers : cpu_count() (souvent)

    TÂCHE ASYNCHRONE (boucle d'événements, await)
      → asyncio (non couvert ici)
      → loop.run_in_executor(executor, func) pour mélanger

  ── PATTERN PRODUCTEUR / CONSOMMATEUR ────────────────────────────────────────────
    import threading, queue

    def producteur(q, données):
        for item in données:
            q.put(item)
        q.put(None)                                # Sentinel

    def consommateur(q, résultats):
        while True:
            item = q.get()
            if item is None:
                break
            résultats.append(traiter(item))
        résultats.append(None)                     # Sentinel de confirmation

    q = queue.Queue(maxsize=50)
    résultats = []
    t_prod = threading.Thread(target=producteur, args=(q, données))
    t_cons = threading.Thread(target=consommateur, args=(q, résultats))
    t_prod.start(); t_cons.start()
    t_prod.join(); t_cons.join()

  ── PATTERN WORKER POOL MANUEL ────────────────────────────────────────────────────
    import threading, queue

    def worker(tâches, résultats):
        while True:
            tâche = tâches.get()
            if tâche is None:
                break
            résultats.put(traiter(tâche))
            tâches.task_done()

    N_WORKERS = 8
    tâches   = queue.Queue()
    résultats = queue.Queue()

    workers = [threading.Thread(target=worker, args=(tâches, résultats), daemon=True)
               for _ in range(N_WORKERS)]
    for w in workers: w.start()

    for item in données:
        tâches.put(item)
    tâches.join()                                  # Attend que tout soit traité

    for _ in workers:
        tâches.put(None)                           # Sentinels pour arrêter les workers

  ── GESTION DES EXCEPTIONS ────────────────────────────────────────────────────────
    # Dans un Thread : les exceptions ne remontent pas au thread principal
    # Solution : capturer et retransmettre via une Queue

    exception_queue = queue.Queue()

    def worker_safe():
        try:
            faire_quelque_chose()
        except Exception as e:
            exception_queue.put(e)

    th = threading.Thread(target=worker_safe)
    th.start(); th.join()

    if not exception_queue.empty():
        raise exception_queue.get()

    # Avec concurrent.futures : les exceptions sont encapsulées dans le Future
    with ThreadPoolExecutor() as executor:
        future = executor.submit(func)
        try:
            résultat = future.result()
        except Exception as e:
            print(f"Erreur : {e}")

  ── TIMEOUT ET ANNULATION ─────────────────────────────────────────────────────────
    # Thread : pas de timeout natif sur join() sans vérification
    th.join(timeout=10.0)
    if th.is_alive():
        print("Thread toujours actif après timeout !")
        # Impossible de forcer l'arrêt d'un Thread Python

    # Processus : arrêt possible
    p.join(timeout=10.0)
    if p.is_alive():
        p.terminate()                              # Graceful
        p.join(timeout=5.0)
        if p.is_alive():
            p.kill()                               # Force

    # concurrent.futures
    future = executor.submit(func)
    try:
        résultat = future.result(timeout=10.0)
    except TimeoutError:
        future.cancel()

  ── PIÈGES COURANTS ───────────────────────────────────────────────────────────────
    # 1. Oublier if __name__ == "__main__" sur Windows/macOS avec spawn
    #    → RecursionError / ImportError au démarrage des processus

    # 2. Partager des objets non-picklables entre processus
    #    → PicklingError (lambda, objets complexes, connexions BDD)
    #    → Solution : initializer= dans Pool pour créer les ressources localement

    # 3. Modifier une liste Manager depuis plusieurs processus
    #    → La mutation directe n'est pas transmise : il faut réassigner
    #    manager_list.append(x)   ← OK (méthode)
    #    manager_list[0] = x      ← OK (item)
    #    manager_list = [x]       ← FAUX (réassignation locale)

    # 4. Deadlock avec Lock
    #    → Ne jamais acquérir plusieurs locks dans des ordres différents entre threads
    #    → Toujours utiliser with pour garantir le release

    # 5. Race condition sur compteur
    #    compteur += 1  ← NON ATOMIQUE, même en Python !
    #    → Utiliser with lock: compteur += 1

    # 6. Fuites de processus en cas d'exception
    #    → Toujours utiliser with mp.Pool() ou finally: pool.terminate()

  ── MEILLEURES PRATIQUES ─────────────────────────────────────────────────────────
    # Toujours utiliser with pour les Executors et Pools
    with ProcessPoolExecutor() as executor: ...

    # Préférer as_completed() à wait() pour traiter les résultats au fil de l'eau
    for future in as_completed(futures): ...

    # Pour multiprocessing, garder les fonctions cibles au niveau module
    # (éviter les lambdas et méthodes non picklables)

    # Pour les données volumineuses entre processus, préférer SharedMemory ou
    # des fichiers partagés plutôt que Queue (qui serialise/copie tout)

    # Utiliser chunksize dans Pool.map() pour réduire l'overhead de communication
    pool.map(func, données, chunksize=max(1, len(données) // (cpu_count() * 4)))

    # Définir daemon=True pour les threads de surveillance qui ne doivent pas
    # bloquer la fin du programme

    # Utiliser threading.local() pour les ressources par thread (connexions BDD...)

  ── RÉFÉRENCES ET IMPORTS COMPLETS ───────────────────────────────────────────────
    import threading
    from threading import (
        Thread, Lock, RLock, Semaphore, BoundedSemaphore,
        Event, Condition, Barrier, Timer,
        current_thread, main_thread, active_count, enumerate,
        get_ident, get_native_id, local
    )

    import multiprocessing as mp
    from multiprocessing import (
        Process, Pool, Queue, JoinableQueue, SimpleQueue, Pipe,
        Lock, RLock, Semaphore, BoundedSemaphore, Event, Condition, Barrier,
        Value, Array, Manager, cpu_count,
        current_process, parent_process, active_children,
        get_context, get_start_method, set_start_method
    )
    from multiprocessing import shared_memory

    import queue
    from queue import Queue, LifoQueue, PriorityQueue, SimpleQueue

    from concurrent.futures import (
        ThreadPoolExecutor, ProcessPoolExecutor,
        Future, wait, as_completed,
        ALL_COMPLETED, FIRST_COMPLETED, FIRST_EXCEPTION
    )

========================================================================================
  FIN DU DOCUMENT
========================================================================================
  Modules couverts : threading, multiprocessing, queue, concurrent.futures
  Classes documentées : Thread, Lock, RLock, Semaphore, Event, Condition, Barrier,
                        Timer, local, Process, Pool, Queue, Pipe, Value, Array,
                        SharedMemory, Manager, ThreadPoolExecutor, ProcessPoolExecutor,
                        Future
  Mars 2026
========================================================================================
```
