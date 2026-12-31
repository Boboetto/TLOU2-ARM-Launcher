# Stato del launcher

Rust + SDL3 + OpenGL ES 3: un solo binario ARM64 di circa 1 MB, con font e shader inclusi. Serve solo
`libSDL3.so.0` (sulla RP6 c'è già). OpenGL ES e non Vulkan perché basta per il menu e KWin lo usa già.

## Fatto
- **Home**: ritratto animato (camera, luce, nebbia, polvere, grana), menu a pennellate, tasto grande Inizia / Riprendi / Gioca.
- **Scelta della copia**: PKG o cartella, anche da scheda SD. Legge CUSA e versione; rifiuta aggiornamenti e altri giochi.
- **Controllo**: spazio libero, RAM + swap, disco di installazione se ce n'è più di uno.
- **Preparazione**: percentuale, tempo rimasto, interruzione e ripresa, errori con percorso del log.
- **Gioca**: animazione, poi il launcher chiude finestra, audio e gamepad e torna quando `tlou2-play` finisce.
- **Impostazioni**: lingua, altezza, fps, energia, suoni. Menu in italiano; in inglese per le altre lingue.
- **Ripristino**: il profilo energia torna quello di prima anche dopo un crash del launcher.
- Senza `tlou2-prepare` o `tlou2-play` mostra un avviso chiaro e resta usabile.

## Provato
Sul laptop, con i comandi finti e PKG finti: flusso intero, interruzione e ripresa, errore, comandi mancanti,
tocco simulato, crash durante il gioco, sessione KDE Wayland virtuale. Binario aarch64 avviato con qemu.
**Non provato**: RP6 vera, gamepad vero, tocco vero, audio ascoltato, passaggio alla finestra vera del gioco.

## Contratto con gli script
- Si cercano in `$TLOU2_ARM_BIN`, poi accanto al launcher, poi in `PATH`.
- `tlou2-prepare <pkg|cartella>`: prima di avviarlo il launcher scrive `game_dir` in `settings.json`.
  Con un PKG è la **destinazione** (es. `~/Games/CUSA10249`); con una cartella è la cartella stessa.
  Alla fine lì deve esserci `eboot.bin`, altrimenti Gioca avvisa e non parte.
- Interrompere = `SIGTERM` a tutto il gruppo di processi, `SIGKILL` dopo 20 s. Riprendere = stesso comando, stessi argomenti.
- `PROGRESS`: meglio un solo `<totale>` per tutta la preparazione, così la percentuale non torna indietro.
- `tlou2-play`: può scrivere `PROGRESS` mentre carica. La finestra del launcher si chiude quando perde il fuoco
  per 1,5 s, o dopo 45 s senza `PROGRESS`. Lo script deve restare vivo finché il gioco è aperto.
- Se il launcher muore, gli script ricevono `SIGTERM`: lì vanno annullate le modifiche fatte da loro.
- `game-session.sh hold` va chiamato con il pid di `tlou2-play`.
- `power` vale `powersave`, `balanced` o `performance`. Lo applica e lo ripristina **il launcher** con `powerprofilesctl`:
  `tlou2-play` non deve toccarlo.
- stderr finisce in `~/.local/state/tlou2-arm/tlou2-{prepare,play}.log`.

## Compilare e provare
- `launcher/build.sh aarch64` (serve podman) → `launcher/dist/aarch64/tlou2-arm-launcher`
- Prova con i comandi finti: `TLOU2_ARM_BIN=$PWD/launcher/fake launcher/dist/x86_64/tlou2-arm-launcher`.
  `TLOU2_LAUNCHER_WINDOW=1` per averlo in finestra.
- Sulla console stessa, senza podman: `launcher/build.sh here` (cargo e SDL3-devel).
- Prova senza finestra: `SDL_VIDEO_DRIVER=offscreen TLOU2_LAUNCHER_WINDOW=1 TLOU2_LAUNCHER_SCRIPT=wait:5000,shot:/tmp/a.ppm,quit`,
  con una `HOME` propria: il launcher scrive nelle impostazioni.
- Immagini ufficiali: `part1.jpg`, `part2.jpg`, `city.jpg`, `title.png` in `~/.local/share/tlou2-arm/art`. Le scarica una volta
  `tlou2-art fetch` dalle pagine pubbliche di Steam; ne ricava anche i banner (`tlou2-steam pictures`). Mai nel repo.
  Senza immagini il launcher disegna da solo lo sfondo.

## Flatpak
- `launcher/flatpak/build.sh <versione>` → `launcher/dist/TLOU2-ARM-<versione>.flatpak` (serve solo `flatpak`, non `flatpak-builder`).
- Contiene solo il launcher. `tlou2-play` e `tlou2-prepare` nel Flatpak sono ponti (`on-host.sh`) verso gli script veri, fuori dalla
  sandbox: driver proprio, limite di memoria di systemd e profili energia lì dentro non funzionano. Cartella degli script: una riga in
  `~/.config/tlou2-arm/scripts`, altrimenti `~/TLOU2-ARM/TLOU2-ARM-Launcher/scripts`.
- `powerprofilesctl` nel Flatpak traduce per `armada-power`.
- Stato e registri: `~/.var/app/io.github.Boboetto.TLOU2ARM/.local/state/tlou2-arm/`.

## Manca
- La prova del percorso intero in una volta sola, dal PKG al gioco pronto. La ricompilazione da sola è provata sulla RP6: 24 minuti.
- Il limite fps non è collegato.
- `heat.py` alterna Eco e Bilanciato per la temperatura: "prestazioni" vale solo fino al suo primo intervento.

## Dubbi
1. Quanto spazio serve davvero oltre al gioco? Ora il launcher chiede 4 GB in più.
2. Serve anche il PKG dell'aggiornamento? Ora viene rifiutato.

## Risolti
- Nativo o shadPS4: gioco ricompilato ARM64 (`librx_game.so`) dentro shadPS4 ARM64 nativo. Confermato da chi lavora sulla RP6.
- Lingue: `tlou2-play` traduce it en fr de es pt pl ru nei codici della PS4.
- Su ArmadaOS `powerprofilesctl` manca: c'è `armada-power`.
