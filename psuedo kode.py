def choose_criteria():
    #Undgå modsigende kriterier ved at definere hvilke kriterier der modsiger hinanden
    CONTRADICTORY = {
        ("Name with >x letters", "Name with <=x letters"),
        ("Explicit", "Not explicit"),
        ...
    }

    #funktion der tjekker om to kriterier er modsigende. returnerer true hvis kriterier (a,b) eller (b,a) findes i CONTRADICTORY. 
    def is_contradict(a, b):
        return (a, b) findes i CONTRADICTORY eller (b, a) findes i CONTRADICTORY

    #definer en variabel der indeholder kriterier
    pool = CRITERIA_OPTIONS

    #Forsøg at finde en mulig kombination af kriterier.
    while True:
        #bland pool variabel
        pool.shuffle()

        #slice pool variable. De første 3 værdier bliver kolonne kriterier, de 3 næste bliver række kriterier.
        cols = pool.slice(0;3)
        rows = pool.slice(3;6)

        #tjek om de udvalgte kriterier er modsigende.
        bad = false #variabel der tjekker om de udvalgte kriterier er gode eller ej.
        for a in cols:
            for b in rows:
                if is_contradict(a, b):
                    bad = True
                    break
            if bad:
                break
        if not bad:
            #accepter kriterierne.
            break
    #indsæt de endelige værdier.
    for i in range(3):
        col_criteria[i] = cols[i]
        row_criteria[i] = rows[i]

        Tkinter configure med labels