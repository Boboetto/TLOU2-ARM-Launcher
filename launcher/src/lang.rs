// SPDX-License-Identifier: GPL-2.0-or-later
//! The words of the launcher in the languages of the game: Italian (the key), English, French, German, Spanish, Portuguese, Polish, Russian.
const ORDER: [&str; 8] = ["it", "en", "fr", "de", "es", "pt", "pl", "ru"];

/// The texts of the scripts are Italian too.
#[rustfmt::skip]
const WORDS: &[[&str; 8]] = &[
["Gioca", "Play", "Jouer", "Spielen", "Jugar", "Jogar", "Graj", "Играть"],
["Riprendi", "Resume", "Reprendre", "Fortsetzen", "Reanudar", "Retomar", "Wznów", "Продолжить"],
["Inizia", "Begin", "Commencer", "Beginnen", "Empezar", "Começar", "Zacznij", "Начать"],
["Impostazioni", "Settings", "Réglages", "Einstellungen", "Ajustes", "Definições", "Ustawienia", "Настройки"],
["Cambia copia del gioco", "Change game copy", "Changer de copie du jeu", "Andere Spielkopie wählen", "Cambiar la copia del juego", "Mudar a cópia do jogo", "Zmień kopię gry", "Сменить копию игры"],
["Esci", "Quit", "Quitter", "Beenden", "Salir", "Sair", "Wyjdź", "Выйти"],
["Prepara il gioco", "Prepare the game", "Préparer le jeu", "Spiel vorbereiten", "Preparar el juego", "Preparar o jogo", "Przygotuj grę", "Подготовить игру"],
["Scegli un'altra copia", "Choose another copy", "Choisir une autre copie", "Andere Kopie wählen", "Elegir otra copia", "Escolher outra cópia", "Wybierz inną kopię", "Выбрать другую копию"],
["Torna al menu", "Back to the menu", "Retour au menu", "Zurück zum Menü", "Volver al menú", "Voltar ao menu", "Wróć do menu", "В меню"],
["Non riesco a salvare", "Cannot save", "Enregistrement impossible", "Speichern nicht möglich", "No se puede guardar", "Não é possível guardar", "Nie można zapisać", "Не удаётся сохранить"],
["Va bene", "OK", "OK", "OK", "Vale", "OK", "OK", "ОК"],
["Questa copia non va bene", "This copy cannot be used", "Cette copie ne convient pas", "Diese Kopie passt nicht", "Esta copia no sirve", "Esta cópia não serve", "Ta kopia nie pasuje", "Эта копия не подходит"],
["Il file non è un PKG di PS4, oppure è incompleto.", "The file is not a PS4 PKG, or it is incomplete.", "Ce fichier n'est pas un PKG PS4, ou il est incomplet.", "Die Datei ist kein PS4-PKG oder unvollständig.", "El archivo no es un PKG de PS4 o está incompleto.", "O ficheiro não é um PKG de PS4 ou está incompleto.", "Plik nie jest pakietem PKG z PS4 albo jest niepełny.", "Это не PKG для PS4, или файл неполный."],
["Nella cartella mancano eboot.bin o sce_sys/param.sfo.", "The folder lacks eboot.bin or sce_sys/param.sfo.", "Il manque eboot.bin ou sce_sys/param.sfo dans le dossier.", "Im Ordner fehlt eboot.bin oder sce_sys/param.sfo.", "En la carpeta falta eboot.bin o sce_sys/param.sfo.", "Na pasta falta eboot.bin ou sce_sys/param.sfo.", "W folderze brakuje eboot.bin lub sce_sys/param.sfo.", "В папке нет eboot.bin или sce_sys/param.sfo."],
["È un aggiornamento, non il gioco intero. Scegli il PKG del gioco.", "This is an update, not the whole game. Choose the PKG of the game.", "C'est une mise à jour, pas le jeu complet. Choisissez le PKG du jeu.", "Das ist ein Update, nicht das ganze Spiel. Wähle das PKG des Spiels.", "Es una actualización, no el juego completo. Elige el PKG del juego.", "É uma atualização, não o jogo completo. Escolhe o PKG do jogo.", "To aktualizacja, a nie cała gra. Wybierz PKG gry.", "Это обновление, а не вся игра. Выберите PKG игры."],
["È", "This is", "C'est", "Das ist", "Es", "É", "To", "Это"],
["Servono", "Needed:", "Il faut", "Nötig:", "Se necesita:", "É preciso:", "Potrzeba:", "Нужно:"],
[" o ", " or ", " ou ", " oder ", " o ", " ou ", " lub ", " или "],
["Non riesco a leggerlo:", "Cannot read it:", "Lecture impossible :", "Nicht lesbar:", "No se puede leer:", "Não é possível ler:", "Nie można odczytać:", "Не удаётся прочитать:"],
["Manca un componente", "A component is missing", "Il manque un composant", "Ein Bestandteil fehlt", "Falta un componente", "Falta um componente", "Brakuje składnika", "Не хватает компонента"],
["non trovato. Deve stare nella stessa cartella del launcher.", "not found. It must be in the same folder as the launcher.", "introuvable. Il doit être dans le dossier du launcher.", "nicht gefunden. Muss im Ordner des Launchers liegen.", "no encontrado. Debe estar en la carpeta del launcher.", "não encontrado. Tem de estar na pasta do launcher.", "nie znaleziono. Musi być w folderze launchera.", "не найден. Он должен лежать в папке лаунчера."],
["Lo spazio non basta", "Not enough space", "Espace insuffisant", "Nicht genug Platz", "No hay espacio suficiente", "Espaço insuficiente", "Za mało miejsca", "Недостаточно места"],
["liberi:", "free:", "libres :", "frei:", "libres:", "livres:", "wolne:", "свободно:"],
["Indietro", "Back", "Retour", "Zurück", "Atrás", "Voltar", "Wstecz", "Назад"],
["Prova lo stesso", "Try anyway", "Essayer quand même", "Trotzdem versuchen", "Probar igualmente", "Tentar mesmo assim", "Spróbuj mimo to", "Всё равно попробовать"],
["Non trovo più la tua copia", "Your copy is not there any more", "Votre copie n'est plus là", "Deine Kopie ist nicht mehr da", "Tu copia ya no está", "A tua cópia já não está lá", "Nie ma już twojej kopii", "Вашей копии больше нет"],
["Non parte", "It does not start", "Impossible de démarrer", "Startet nicht", "No arranca", "Não arranca", "Nie uruchamia się", "Не запускается"],
["Non trovo il gioco", "The game is not there", "Jeu introuvable", "Spiel nicht gefunden", "No encuentro el juego", "Jogo não encontrado", "Nie znaleziono gry", "Игра не найдена"],
["Se è su una scheda di memoria, controlla che sia inserita.", "If it is on a memory card, check that it is inserted.", "S'il est sur une carte mémoire, vérifiez qu'elle est insérée.", "Falls es auf einer Speicherkarte liegt: Ist sie eingelegt?", "Si está en una tarjeta de memoria, comprueba que esté puesta.", "Se está num cartão de memória, verifica se está inserido.", "Jeśli jest na karcie pamięci, sprawdź, czy jest włożona.", "Если она на карте памяти, проверьте, вставлена ли карта."],
["Interrompere?", "Stop here?", "Interrompre ?", "Abbrechen?", "¿Interrumpir?", "Interromper?", "Przerwać?", "Прервать?"],
["Il lavoro già fatto resta. Potrai riprendere da qui.", "What is done stays. You can resume from here.", "Le travail déjà fait est gardé. Vous pourrez reprendre ici.", "Das Erledigte bleibt. Du kannst hier weitermachen.", "Lo hecho se conserva. Podrás seguir desde aquí.", "O que está feito fica. Podes retomar daqui.", "To, co gotowe, zostaje. Możesz wznowić od tego miejsca.", "Сделанное сохранится. Можно продолжить отсюда."],
["Continua", "Keep going", "Continuer", "Weitermachen", "Continuar", "Continuar", "Kontynuuj", "Продолжать"],
["Interrompi", "Stop", "Interrompre", "Abbrechen", "Interrumpir", "Interromper", "Przerwij", "Прервать"],
["Il gioco si è chiuso con un errore", "The game closed with an error", "Le jeu s'est fermé sur une erreur", "Das Spiel endete mit einem Fehler", "El juego se cerró con un error", "O jogo fechou com um erro", "Gra zamknęła się z błędem", "Игра закрылась с ошибкой"],
["La preparazione si è fermata", "The preparation stopped", "La préparation s'est arrêtée", "Die Vorbereitung brach ab", "La preparación se detuvo", "A preparação parou", "Przygotowanie zatrzymało się", "Подготовка остановилась"],
["Dettagli in", "Details in", "Détails dans", "Einzelheiten in", "Detalles en", "Detalhes em", "Szczegóły w", "Подробности в"],
["Invio", "Enter", "Entrée", "Enter", "Intro", "Enter", "Enter", "Enter"],
["PARTE II", "PART II", "PART II", "PART II", "PARTE II", "PARTE II", "PART II", "PART II"],
["Per uscire dal gioco: View + Menu per 2 secondi", "To leave the game: hold View + Menu for 2 seconds", "Pour quitter le jeu : View + Menu pendant 2 secondes", "Spiel beenden: View + Menu 2 Sekunden halten", "Para salir del juego: View + Menu durante 2 segundos", "Para sair do jogo: View + Menu durante 2 segundos", "Wyjście z gry: przytrzymaj View + Menu 2 sekundy", "Выход из игры: держите View + Menu 2 секунды"],
["La preparazione riprende da dove era rimasta", "The preparation resumes where it was", "La préparation reprend où elle en était", "Die Vorbereitung geht dort weiter, wo sie war", "La preparación sigue donde se quedó", "A preparação continua de onde parou", "Przygotowanie ruszy od miejsca przerwania", "Подготовка продолжится с того же места"],
["Scegli la tua copia: un PKG o la cartella del gioco", "Choose your own copy: a PKG or the game folder", "Choisissez votre copie : un PKG ou le dossier du jeu", "Wähle deine Kopie: ein PKG oder den Spielordner", "Elige tu copia: un PKG o la carpeta del juego", "Escolhe a tua cópia: um PKG ou a pasta do jogo", "Wybierz swoją kopię: PKG lub folder gry", "Выберите свою копию: PKG или папку игры"],
["La tua copia", "Your copy", "Votre copie", "Deine Kopie", "Tu copia", "A tua cópia", "Twoja kopia", "Ваша копия"],
["Scegli un PKG o una cartella con eboot.bin", "Choose a PKG or a folder with eboot.bin", "Choisissez un PKG ou un dossier avec eboot.bin", "Wähle ein PKG oder einen Ordner mit eboot.bin", "Elige un PKG o una carpeta con eboot.bin", "Escolhe um PKG ou uma pasta com eboot.bin", "Wybierz PKG lub folder z eboot.bin", "Выберите PKG или папку с eboot.bin"],
["Qui non ci sono cartelle né PKG", "No folders or PKG files here", "Ni dossier ni PKG ici", "Hier sind weder Ordner noch PKG", "Aquí no hay carpetas ni PKG", "Aqui não há pastas nem PKG", "Nie ma tu folderów ani plików PKG", "Здесь нет папок и PKG"],
["cartella del gioco", "game folder", "dossier du jeu", "Spielordner", "carpeta del juego", "pasta do jogo", "folder gry", "папка игры"],
["Cartella personale", "Home folder", "Dossier personnel", "Persönlicher Ordner", "Carpeta personal", "Pasta pessoal", "Katalog domowy", "Домашняя папка"],
["Apri", "Open", "Ouvrir", "Öffnen", "Abrir", "Abrir", "Otwórz", "Открыть"],
["Prima di partire", "Before we start", "Avant de commencer", "Bevor es losgeht", "Antes de empezar", "Antes de começar", "Zanim zaczniemy", "Перед началом"],
["Gioco", "Game", "Jeu", "Spiel", "Juego", "Jogo", "Gra", "Игра"],
["cartella già estratta", "folder, already extracted", "dossier déjà extrait", "Ordner, schon entpackt", "carpeta ya extraída", "pasta já extraída", "folder, już rozpakowany", "папка, уже распакована"],
["Copia", "Copy", "Copie", "Kopie", "Copia", "Cópia", "Kopia", "Копия"],
["poca: possibili chiusure improvvise", "low: the game may close suddenly", "faible : le jeu peut se fermer d'un coup", "wenig: das Spiel kann plötzlich enden", "poca: el juego puede cerrarse de golpe", "pouca: o jogo pode fechar de repente", "mało: gra może się nagle zamknąć", "мало: игра может внезапно закрыться"],
["basta", "enough", "suffisant", "genug", "suficiente", "chega", "wystarczy", "хватает"],
["Memoria", "Memory", "Mémoire", "Speicher", "Memoria", "Memória", "Pamięć", "Память"],
["non bastano, servono", "not enough, needed:", "insuffisant, il faut", "zu wenig, nötig:", "no basta, se necesita:", "não chega, é preciso:", "za mało, potrzeba:", "мало, нужно:"],
["bastano, servono", "enough, needed:", "suffisant, il faut", "genug, nötig:", "suficiente, se necesita:", "chega, é preciso:", "wystarczy, potrzeba:", "хватает, нужно:"],
["Spazio libero", "Free space", "Espace libre", "Freier Platz", "Espacio libre", "Espaço livre", "Wolne miejsce", "Свободное место"],
["Installa in", "Install in", "Installer dans", "Installieren in", "Instalar en", "Instalar em", "Zainstaluj w", "Установить в"],
["Cartella", "Folder", "Dossier", "Ordner", "Carpeta", "Pasta", "Folder", "Папка"],
["PRONTO", "READY", "PRÊT", "BEREIT", "LISTO", "PRONTO", "GOTOWE", "ГОТОВО"],
["Mi fermo e salvo il punto raggiunto", "Stopping and saving where we are", "Arrêt en gardant l'avancement", "Halte an und merke mir die Stelle", "Me detengo y guardo el punto", "A parar e a guardar o ponto", "Zatrzymuję i zapisuję postęp", "Останавливаюсь и сохраняю место"],
["Comincio", "Starting", "C'est parti", "Es geht los", "Empezando", "A começar", "Zaczynam", "Начинаю"],
["Circa", "About", "Environ", "Etwa", "Unos", "Cerca de", "Około", "Примерно"],
["ore", "hours", "heures", "Stunden", "horas", "horas", "godz.", "ч."],
["minuti", "minutes", "minutes", "Minuten", "minutos", "minutos", "min", "мин."],
["Circa un minuto", "About a minute", "Environ une minute", "Etwa eine Minute", "Cerca de un minuto", "Cerca de um minuto", "Około minuty", "Около минуты"],
["Tieni la console in carica", "Keep the console plugged in", "Gardez la console branchée", "Lass die Konsole am Ladegerät", "Deja la consola cargando", "Mantém a consola a carregar", "Trzymaj konsolę na ładowarce", "Держите консоль на зарядке"],
["Risparmio", "Power saving", "Économie", "Sparsam", "Ahorro", "Poupança", "Oszczędny", "Экономия"],
["Bilanciato", "Balanced", "Équilibré", "Ausgewogen", "Equilibrado", "Equilibrado", "Zrównoważony", "Сбалансированный"],
["Prestazioni", "Performance", "Performances", "Leistung", "Rendimiento", "Desempenho", "Wydajność", "Производительность"],
["Accesi", "On", "Activés", "An", "Activados", "Ligados", "Włączone", "Включены"],
["Spenti", "Off", "Désactivés", "Aus", "Desactivados", "Desligados", "Wyłączone", "Выключены"],
["Lingua", "Language", "Langue", "Sprache", "Idioma", "Idioma", "Język", "Язык"],
["La lingua del gioco e di questi menu.", "Language of the game and of these menus.", "La langue du jeu et de ces menus.", "Sprache des Spiels und dieser Menüs.", "El idioma del juego y de estos menús.", "O idioma do jogo e destes menus.", "Język gry i tych menu.", "Язык игры и этих меню."],
["Altezza della scena", "Scene height", "Hauteur de l'image", "Bildhöhe", "Altura de la imagen", "Altura da imagem", "Wysokość obrazu", "Высота картинки"],
["Quante righe disegna il gioco. Sotto 1080 l'immagine viene ingrandita e resa più nitida.", "How many lines the game draws. Below 1080 the picture is enlarged and sharpened.", "Nombre de lignes dessinées. Sous 1080, l'image est agrandie et affinée.", "So viele Zeilen zeichnet das Spiel. Unter 1080 wird vergrößert und geschärft.", "Cuántas líneas dibuja el juego. Por debajo de 1080 se amplía y se enfoca.", "Quantas linhas o jogo desenha. Abaixo de 1080 a imagem é ampliada e afinada.", "Ile linii rysuje gra. Poniżej 1080 obraz jest powiększany i wyostrzany.", "Сколько строк рисует игра. Ниже 1080 картинка увеличивается и делается чётче."],
["Luci e ombre", "Lights and shadows", "Lumières et ombres", "Licht und Schatten", "Luces y sombras", "Luzes e sombras", "Światła i cienie", "Свет и тени"],
["Piene", "Full", "Complètes", "Voll", "Completas", "Completas", "Pełne", "Полные"],
["Leggere", "Light", "Légères", "Leicht", "Ligeras", "Leves", "Lekkie", "Лёгкие"],
["Leggere: meno ombre e riflessi, e il gioco va un po' più veloce.", "Light: fewer shadows and reflections, and the game runs a little faster.", "Légères : moins d'ombres et de reflets, le jeu va un peu plus vite.", "Leicht: weniger Schatten und Spiegelungen, das Spiel läuft etwas schneller.", "Ligeras: menos sombras y reflejos, y el juego va un poco más rápido.", "Leves: menos sombras e reflexos, e o jogo corre um pouco mais depressa.", "Lekkie: mniej cieni i odbić, gra działa trochę szybciej.", "Лёгкие: меньше теней и отражений, игра идёт чуть быстрее."],
["Immagini intermedie", "Pictures in between", "Images intermédiaires", "Zwischenbilder", "Imágenes intermedias", "Imagens intermédias", "Klatki pośrednie", "Промежуточные кадры"],
["Accese", "Drawn", "Activées", "An", "Activadas", "Ligadas", "Włączone", "Включены"],
["Spente", "None", "Désactivées", "Aus", "Desactivadas", "Desligadas", "Wyłączone", "Выключены"],
["Tra due immagini del gioco ne viene calcolata una in più: il movimento è più fluido, ma i comandi rispondono un po' dopo e ai bordi può vedersi qualche sbavatura.", "One more picture is worked out between two of the game: motion is smoother, but the controls answer a little later and edges may smear.", "Une image de plus est calculée entre deux images du jeu : le mouvement est plus fluide, mais les commandes répondent un peu plus tard et les bords peuvent baver.", "Zwischen zwei Bildern des Spiels wird ein weiteres berechnet: Bewegungen sind flüssiger, aber die Steuerung antwortet etwas später und Kanten können verschmieren.", "Entre dos imágenes del juego se calcula una más: el movimiento es más fluido, pero los controles responden un poco después y los bordes pueden emborronarse.", "Entre duas imagens do jogo é calculada mais uma: o movimento é mais fluido, mas os comandos respondem um pouco depois e as margens podem borrar.", "Między dwiema klatkami gry obliczana jest dodatkowa: ruch jest płynniejszy, ale sterowanie reaguje nieco później, a krawędzie mogą się rozmywać.", "Между двумя кадрами игры вычисляется ещё один: движение плавнее, но управление отвечает чуть позже, а края могут смазываться."],
["Profilo energia", "Power profile", "Profil d'énergie", "Energieprofil", "Perfil de energía", "Perfil de energia", "Profil zasilania", "Профиль питания"],
["Vale solo durante il gioco. Alla chiusura torna quello di prima.", "Only while playing. The previous one comes back afterwards.", "Seulement pendant le jeu. L'ancien revient ensuite.", "Nur beim Spielen. Danach gilt wieder das alte.", "Solo mientras juegas. Después vuelve el anterior.", "Só enquanto jogas. Depois volta o anterior.", "Tylko podczas gry. Potem wraca poprzedni.", "Только во время игры. Потом вернётся прежний."],
["Suoni del launcher", "Launcher sounds", "Sons du launcher", "Klänge des Launchers", "Sonidos del launcher", "Sons do launcher", "Dźwięki launchera", "Звуки лаунчера"],
["Le corde e la pioggia di questi menu.", "The strings and the rain of these menus.", "Les cordes et la pluie de ces menus.", "Die Saiten und der Regen dieser Menüs.", "Las cuerdas y la lluvia de estos menús.", "As cordas e a chuva destes menus.", "Struny i deszcz tych menu.", "Струны и дождь в этих меню."],
["Cambia", "Change", "Modifier", "Ändern", "Cambiar", "Mudar", "Zmień", "Изменить"],
["Preparazione", "Preparation", "Préparation", "Vorbereitung", "Preparación", "Preparação", "Przygotowanie", "Подготовка"],
["Avvio", "Starting", "Démarrage", "Startet", "Iniciando", "A iniciar", "Uruchamianie", "Запуск"],
["Aggiungere il gioco a Steam?", "Add the game to Steam?", "Ajouter le jeu à Steam ?", "Spiel zu Steam hinzufügen?", "¿Añadir el juego a Steam?", "Adicionar o jogo ao Steam?", "Dodać grę do Steam?", "Добавить игру в Steam?"],
["Così lo trovi anche in modalità gioco. Lo chiedo solo ora: poi si fa dalle impostazioni.", "Then you find it in game mode too. Asked only once: later it is in the settings.", "Il apparaîtra aussi en mode jeu. Question posée une seule fois : ensuite, dans les réglages.", "Dann ist es auch im Spielmodus da. Ich frage nur einmal, später geht es in den Einstellungen.", "Así aparece también en el modo juego. Solo pregunto una vez: después, en los ajustes.", "Assim aparece também no modo de jogo. Só pergunto uma vez: depois, nas definições.", "Będzie też w trybie gry. Pytam tylko raz, potem znajdziesz to w ustawieniach.", "Тогда она будет и в игровом режиме. Спрашиваю один раз, потом это есть в настройках."],
["Aggiungi", "Add", "Ajouter", "Hinzufügen", "Añadir", "Adicionar", "Dodaj", "Добавить"],
["Non ora", "Not now", "Pas maintenant", "Nicht jetzt", "Ahora no", "Agora não", "Nie teraz", "Не сейчас"],
["Aggiunto", "Added", "Ajouté", "Hinzugefügt", "Añadido", "Adicionado", "Dodano", "Добавлено"],
["Aggiunto a Steam", "Added to Steam", "Ajouté à Steam", "Zu Steam hinzugefügt", "Añadido a Steam", "Adicionado ao Steam", "Dodano do Steam", "Добавлено в Steam"],
["Lo trovi tra i giochi non Steam al prossimo avvio di Steam.", "It is among the non-Steam games the next time Steam starts.", "Il sera parmi les jeux non-Steam au prochain démarrage de Steam.", "Beim nächsten Start von Steam steht es bei den fremden Spielen.", "Estará entre los juegos ajenos a Steam cuando Steam se inicie de nuevo.", "Estará entre os jogos que não são do Steam no próximo arranque.", "Będzie wśród gier spoza Steam po ponownym uruchomieniu Steam.", "Появится среди сторонних игр при следующем запуске Steam."],
["Per trovarlo anche in modalità gioco.", "To find it in game mode too.", "Pour l'avoir aussi en mode jeu.", "Damit es auch im Spielmodus da ist.", "Para tenerlo también en el modo juego.", "Para o ter também no modo de jogo.", "Aby mieć ją też w trybie gry.", "Чтобы она была и в игровом режиме."],
["Steam è aperto: chiudilo e riprova.", "Steam is open: close it and try again.", "Steam est ouvert : fermez-le et réessayez.", "Steam läuft: schließe es und versuche es noch einmal.", "Steam está abierto: ciérralo e inténtalo de nuevo.", "O Steam está aberto: fecha-o e tenta de novo.", "Steam jest otwarty: zamknij go i spróbuj ponownie.", "Steam открыт: закройте его и попробуйте снова."],
["Non trovo Steam su questa console.", "Steam is not on this console.", "Steam est introuvable sur cette console.", "Steam ist auf dieser Konsole nicht vorhanden.", "No encuentro Steam en esta consola.", "Não encontro o Steam nesta consola.", "Nie znaleziono Steam na tej konsoli.", "Steam на этой консоли не найден."],
["Preparo la memoria", "Preparing the memory", "Préparation de la mémoire", "Speicher wird vorbereitet", "Preparando la memoria", "A preparar a memória", "Przygotowuję pamięć", "Готовлю память"],
["Preparo gli shader", "Preparing the shaders", "Préparation des shaders", "Shader werden vorbereitet", "Preparando los shaders", "A preparar os shaders", "Przygotowuję shadery", "Готовлю шейдеры"],
["Avvio il gioco", "Starting the game", "Démarrage du jeu", "Spiel wird gestartet", "Iniciando el juego", "A iniciar o jogo", "Uruchamiam grę", "Запускаю игру"],
["Si parte", "Here we go", "C'est parti", "Es geht los", "Allá vamos", "Aqui vamos nós", "Ruszamy", "Поехали"],
["Estraggo i file del gioco", "Extracting the files of the game", "Extraction des fichiers du jeu", "Spieldateien werden entpackt", "Extrayendo los archivos del juego", "A extrair os ficheiros do jogo", "Rozpakowuję pliki gry", "Распаковываю файлы игры"],
["Controllo il gioco", "Checking the game", "Vérification du jeu", "Spiel wird geprüft", "Comprobando el juego", "A verificar o jogo", "Sprawdzam grę", "Проверяю игру"],
["Preparo il ricompilatore", "Preparing the recompiler", "Préparation du recompilateur", "Recompiler wird vorbereitet", "Preparando el recompilador", "A preparar o recompilador", "Przygotowuję rekompilator", "Готовлю рекомпилятор"],
["Traduco le librerie del gioco", "Translating the libraries of the game", "Traduction des bibliothèques du jeu", "Spielbibliotheken werden übersetzt", "Traduciendo las bibliotecas del juego", "A traduzir as bibliotecas do jogo", "Tłumaczę biblioteki gry", "Перевожу библиотеки игры"],
["Compilo le librerie del gioco", "Compiling the libraries of the game", "Compilation des bibliothèques du jeu", "Spielbibliotheken werden kompiliert", "Compilando las bibliotecas del juego", "A compilar as bibliotecas do jogo", "Kompiluję biblioteki gry", "Компилирую библиотеки игры"],
["Traduco il codice del gioco", "Translating the code of the game", "Traduction du code du jeu", "Spielcode wird übersetzt", "Traduciendo el código del juego", "A traduzir o código do jogo", "Tłumaczę kod gry", "Перевожу код игры"],
["Compilo il codice del gioco", "Compiling the code of the game", "Compilation du code du jeu", "Spielcode wird kompiliert", "Compilando el código del juego", "A compilar o código do jogo", "Kompiluję kod gry", "Компилирую код игры"],
["Non riesco a preparare il compilatore: serve internet", "The compiler could not be prepared: internet is needed", "Impossible de préparer le compilateur : internet est nécessaire", "Der Compiler konnte nicht vorbereitet werden: Internet wird benötigt", "No se pudo preparar el compilador: hace falta internet", "Não foi possível preparar o compilador: é preciso internet", "Nie udało się przygotować kompilatora: potrzebny jest internet", "Не удалось подготовить компилятор: нужен интернет"],
["La compilazione non è riuscita", "The compilation failed", "La compilation a échoué", "Die Kompilierung ist fehlgeschlagen", "La compilación ha fallado", "A compilação falhou", "Kompilacja nie powiodła się", "Не удалось выполнить компиляцию"],
["L'estrazione non è riuscita", "The extraction failed", "L'extraction a échoué", "Das Entpacken ist fehlgeschlagen", "La extracción ha fallado", "A extração falhou", "Rozpakowanie nie powiodło się", "Не удалось распаковать файлы"],
["Questa copia non è la CUSA10249: per ora funziona solo quella", "This copy is not CUSA10249: only that one works for now", "Cette copie n'est pas la CUSA10249 : seule celle-ci fonctionne pour l'instant", "Diese Kopie ist nicht CUSA10249: Bisher funktioniert nur diese", "Esta copia no es la CUSA10249: por ahora solo funciona esa", "Esta cópia não é a CUSA10249: por agora só essa funciona", "To nie jest kopia CUSA10249: na razie działa tylko ona", "Это не CUSA10249: пока работает только эта версия"],
["Questa versione del gioco non è quella conosciuta", "This version of the game is not the known one", "Cette version du jeu n'est pas celle connue", "Diese Version des Spiels ist nicht die bekannte", "Esta versión del juego no es la conocida", "Esta versão do jogo não é a conhecida", "To nie jest znana wersja gry", "Эта версия игры неизвестна"],
["Memoria occupata o gioco già aperto: chiudi le altre app e riprova", "Memory in use or game already open: close other apps and try again", "Mémoire occupée ou jeu déjà ouvert : fermez les autres applis et réessayez", "Speicher belegt oder Spiel schon offen: andere Apps schließen und erneut versuchen", "Memoria ocupada o juego ya abierto: cierra las otras apps y prueba otra vez", "Memória ocupada ou jogo já aberto: fecha as outras apps e tenta de novo", "Pamięć zajęta albo gra już działa: zamknij inne aplikacje i spróbuj ponownie", "Память занята или игра уже открыта: закройте другие приложения и попробуйте снова"],
["Memoria esaurita: il gioco è stato chiuso per proteggere la console", "Out of memory: the game was closed to protect the console", "Mémoire épuisée : le jeu a été fermé pour protéger la console", "Speicher voll: Das Spiel wurde zum Schutz der Konsole beendet", "Sin memoria: el juego se cerró para proteger la consola", "Sem memória: o jogo foi fechado para proteger a consola", "Brak pamięci: gra została zamknięta, by chronić konsolę", "Память кончилась: игра закрыта, чтобы защитить консоль"],
["La GPU si è bloccata: il gioco è stato chiuso", "The GPU hung: the game was closed", "Le GPU s'est bloqué : le jeu a été fermé", "Die GPU blieb hängen: Das Spiel wurde beendet", "La GPU se bloqueó: el juego se cerró", "A GPU bloqueou: o jogo foi fechado", "GPU się zawiesiło: gra została zamknięta", "Видеочип завис: игра закрыта"],
];

pub fn tr(lang: &str, it: &'static str, en: &'static str) -> &'static str {
    let Some(col) = ORDER.iter().position(|l| *l == lang) else { return en };
    WORDS.iter().find(|w| w[0] == it).map_or(if col == 0 { it } else { en }, |w| w[col])
}

/// Text that comes from a script, in Italian: the same when it is not in the list.
pub fn script(lang: &str, text: &str) -> String {
    let col = ORDER.iter().position(|l| *l == lang).unwrap_or(1);
    WORDS.iter().find(|w| w[0] == text).map_or(text, |w| w[col]).to_string()
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Every text of the source is in the list, with the same English.
    #[test]
    fn complete() {
        let src = [include_str!("main.rs"), include_str!("browse.rs")].concat();
        let re = |s: &str| -> Vec<(String, String)> {
            let mut out = vec![];
            for start in ["tr(\"", " t(\"", "![t(\""] {
                for part in s.split(start).skip(1) {
                    let Some((it, rest)) = part.split_once("\", \"") else { continue };
                    let Some((en, _)) = rest.split_once('"') else { continue };
                    out.push((it.into(), en.into()));
                }
            }
            out
        };
        let used = re(&src);
        assert!(used.len() > 60);
        for (it, en) in used {
            let row = WORDS.iter().find(|w| w[0] == it).unwrap_or_else(|| panic!("missing: {it}"));
            assert_eq!(row[1], en, "{it}");
        }
        for (i, w) in WORDS.iter().enumerate() {
            assert!(w.iter().all(|t| !t.is_empty()), "{}", w[0]);
            assert!(WORDS[..i].iter().all(|o| o[0] != w[0]), "twice: {}", w[0]);
        }
    }
}
