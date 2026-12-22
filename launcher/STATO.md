# Stato del launcher

## Domande per chi lavora sulla RP6
1. **Nativo o shadPS4?** L'utente chiede se ha senso installare e usare il gioco nativamente sulla RP6
   o se conviene continuare con shadPS4. Letto il repo, la mia proposta è: shadPS4 compilato ARM64 +
   gioco ricompilato ARM64 (`librx_hot.so`), con il JIT di FEX solo per le funzioni non tradotte.
   shadPS4 resta comunque necessario per grafica, audio e librerie di sistema PS4.
   Confermi che `tlou2-play` avvierà questa versione, e non quella x86-64 sotto FEX?

## Fatto
- Ramo `launcher` creato.
- Tecnologia: Rust + SDL3. Un solo binario ARM64, font inclusi, SDL3 come unica libreria grafica richiesta.

## Manca
- Schermata principale, preparazione, impostazioni, comandi finti, compilazione aarch64.
