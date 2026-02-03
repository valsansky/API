# Importer requests til API-kommunikation
import requests
# Importer autentificering fra auth.py
from auth import get_token
# Importer random til valg af kriterier
import random

# Importer tkinter
from tkinter import *
from tkinter import ttk
from tkinter import messagebox

# Basis URL for Spotify API
BASE_URL = "https://api.spotify.com/v1"

# kommunikation med Spotify

def get_track(track_id):
    """
    Henter en sang fra Spotify vha dens ID.
        track_id: Sangens Spotify ID
    retunerer sangdata fra Spotify API
    """
    # Hent autentificerings-token
    token = get_token()
    #  headers med autentificering
    headers = {"Authorization": f"Bearer {token}"}
    # API-call til spotify
    response = requests.get(f"{BASE_URL}/tracks/{track_id}", headers=headers)
    # Tjek om anmodningen gik igennem
    if response.status_code != 200:
        raise Exception(f"Spotify API error: {response.status_code} - {response.text}")
    # Returner dataen som en dictionary
    return response.json()

# Søg igennem API
def search_tracks(query, limit=5):
    """
    Søger efter sange baseret på søgeinput.
        query: tekst der søges efter (kunstner, sang...)
        limit: max antal søge resultater
        
    retunerer liste af sangdata fra Spotify
    """
    token = get_token()
    #opret headers med autentificering
    headers = {"Authorization": f"Bearer {token}"}
    #opret søgeparametre
    params = {"q": query, "type": "track", "limit": limit}
    #søgeanmodning til Spotify
    response = requests.get(f"{BASE_URL}/search", headers=headers, params=params)
    # Tjek om anmodningen gik igennnem
    if response.status_code != 200:
        raise Exception(f"Spotify API error: {response.status_code} - {response.text}")
    # Returnr sange fra resultat
    return response.json().get("tracks", {}).get("items", [])

#SETUP AF GUI
#3x3 grid til valgte sange
chosenSongs = [[None for _ in range(3)] for _ in range(3)]

# Tkinter setup
root = Tk()
root.title("projekt")
mainframe = ttk.Frame(root, padding="6 6 12 12")
mainframe.grid(column=0, row=0, sticky=(N,W,E,S))
root.columnconfigure(0, weight=1)
root.rowconfigure(0, weight=1)

# SØGE OG POPUP SYSTEM

# Lager for alle søgefelter i gitteret
entry_widgets = {} # nøgle: (række, kolonne) -> værdi: Entry widget

# Omvendt opslag: find koordinater fra Entry widget
entry_coords = {} # nøgle: Entry widget -> værdi: (række, kolonne)

# Debounce-system: ved hver søgning venter vi 400ms før vi søger
# Dette forhindrer at vi søger for hvert tastetryk
search_after_ids = {} # nøgle: Entry widget -> værdi: tidsplan-ID

# Variabel for popup-listen med søgeresultater
popup = None # det nuværende popup-vindue
popup_entry = None # Entry widget som popup er tilknyttet
popup_results = [] # sanglisten som vises i popup

#Initialisér kolonne- og rækketitler (tal fra 0-2)
col_titles = [_ for _ in range(3)]
row_titles = [_ for _ in range(3)]

# Opret labels for kolonne-titler (disse skal opdateres til kriterier senere)
col_title_labels = []
row_title_labels = []
# Lav overskrifter for hver kolonne
for c, title in enumerate(col_titles):
    lbl = ttk.Label(mainframe, text=title, anchor="center", width=18)
    lbl.grid(row=0, column=c+1, padx=2, pady=2, sticky=(W,E))
    col_title_labels.append(lbl)

# Lav 3x3 gitter med søgefelter
for r in range(3):
    # Opret rækkelabel for hver række
    rlbl = ttk.Label(mainframe, text=row_titles[r], anchor="center", width=28)
    rlbl.grid(row=r+1, column=0, padx=2, pady=2, sticky=(W,E))
    row_title_labels.append(rlbl)

    # Opret 3 søgefelter i denne række
    for c in range(3):
        # Opret et tekstinputfelt
        e = ttk.Entry(mainframe, width=28)
        e.grid(row=r+1, column=c+1, padx=2, pady=2, sticky=(W,E))
        # Gem widget i ordbog
        entry_widgets[(r,c)] = e
        entry_coords[e] = (r,c)

        # Når søgefeltet får fokus, skjul popup-listen
        def on_focus_in(event, ent=e):
            hide_popup()

        # Når brugeren skriver, vent 400ms før søgning (debounce)
        def schedule_search(event, ent=e):
            # Annuller eventuel tidligere planlagt søgning
            aid = search_after_ids.get(ent)
            if aid:
                ent.after_cancel(aid)
            # Plan ny søgning om 400 millisekunder
            search_after_ids[ent] = ent.after(400, lambda e=ent: do_search(e))

        # Hvis brugeren trykker Enter, vælg første resultat fra popup
        def on_return(event, ent=e):
            if popup and popup.size() > 0:
                select_popup_index(0)

        # Bind disse funktioner til tastaturbegivenheder
        e.bind("<FocusIn>", on_focus_in)
        e.bind("<KeyRelease>", schedule_search)
        e.bind("<Return>", on_return)

# SØGE OG POPUP FUNKTIONER
        
def do_search(entry_widget):
    """
    Søger på Spotify når brugeren skriver i et søgefelt.
    funktionrn bliver kaldt med 400ms forsinkelse (debounce).
    """
    # Hent teksten som brugeren har skrevet
    query = entry_widget.get().strip()
    # Hvis der ikke er noget tekst, skjul popup og stop
    if not query:
        hide_popup()
        return
    # Prøv at søge på Spotify
    try:
        results = search_tracks(query, limit=6)
    except Exception as ex:
        # Hvis noget går galt,  skjul popup
        hide_popup()
        return
    # Vis popup med søgeresultater
    show_popup_for_entry(entry_widget, results)

def show_popup_for_entry(entry_widget, results):
    """
    Viser en dropdown-liste med søgeresultater under søgefeltet.
    Brugeren kan klikke eller navigere for at vælge en sang.
    """
    global popup, popup_entry, popup_results
    # Skjul eventuel eksisterende popup først
    hide_popup()
    # Hvis der ingen resultater er, stop
    if not results:
        return
    # Gem hvilken søgefelt denne popup tilhører
    popup_entry = entry_widget
    popup_results = results

    # Opret et nyt popup-vindue (uden decoratør som normalt vindue)
    popup = Toplevel(root)
    popup.wm_overrideredirect(True)
    
    # Opret en listbox widget hvor sanglisten kan vises
    listbox = Listbox(popup, width=60, height=min(6, len(results)))
    listbox.pack(side=LEFT, fill=BOTH, expand=True)
    
    # Tilføj en scrollbar så man kan scrolle gennem lange lister
    scrollbar = Scrollbar(popup, orient=VERTICAL, command=listbox.yview)
    scrollbar.pack(side=RIGHT, fill=Y)
    listbox.config(yscrollcommand=scrollbar.set)

    # Fyld listboxen med søgeresultater (sangnavn — kunstner)
    for item in results:
        name = item.get("name", "")
        artist = item.get("artists", [{}])[0].get("name", "")
        listbox.insert(END, f"{name} — {artist}")

    # Placeér popup vinduet lige under søgefeltet
    x = entry_widget.winfo_rootx()
    y = entry_widget.winfo_rooty() + entry_widget.winfo_height()
    popup.geometry(f"+{x}+{y}")

    # Bind funktioner til museklik og tastaturhandlinger i listboxen
    def on_select(evt):
        # Når brugeren vælger en sang (enten med tast eller mus)
        sel = listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        select_popup_index(idx)

    def on_double(evt):
        # Dobbelt-klik vælger også en sang
        on_select(evt)

    def on_escape(evt):
        # Escape-knappen lukker popup-listen
        hide_popup()

    # Tilknyt disse funktioner til listboxen
    listbox.bind("<<ListboxSelect>>", on_select)
    listbox.bind("<Double-Button-1>", on_double)
    listbox.bind("<Escape>", on_escape)
    listbox.focus_set()

def select_popup_index(idx):
    """
    Kalder når brugeren vælger en sang fra popup-listen.
    Gemmer sangen i gitteret hvis den opfylder både række- og kolonne-kriterier.
    """
    global popup, popup_entry, popup_results
    # Hent sangen fra resultat-listen
    try:
        track = popup_results[idx]
    except Exception:
        return
    
    # Find hvilken celle (række og kolonne) denne sang skal gå ind i
    coords = entry_coords.get(popup_entry)
    if coords:
        r, c = coords
        # Hent kriterier for denne celle
        col_req = col_criteria[c]
        row_req = row_criteria[r]
        # Tjek om sangen opfylder både kolonne OG række krav
        ok_col = evaluate_criterion(track, col_req)
        ok_row = evaluate_criterion(track, row_req)
        
        if ok_col and ok_row:
            # Sangen er god! Gem den i gitteret
            chosenSongs[r][c] = track
            # Vis sangnavn og kunstner i søgefeltet
            name = track.get("name", "")
            artist = track.get("artists", [{}])[0].get("name", "")
            popup_entry.delete(0, END)
            popup_entry.insert(0, f"{name} — {artist}")
        else:
            # Sangen opfylder ikke kriterierne - ryd cellen
            chosenSongs[r][c] = None
            popup_entry.delete(0, END)
    
    # Luk popup-listen
    hide_popup()
    
    # Tæl et forsøg
    global attempts
    attempts += 1
    update_status_labels()
    
    # Hvis spilleren har brugt alle forsøg, tjek hele gitteret
    if attempts >= max_attempts:
        check_board()

def hide_popup():
    """
    Lukker og rydder popup-listen.
    """
    global popup, popup_entry, popup_results
    if popup:
        try:
            popup.destroy()
        except Exception:
            pass
    popup = None
    popup_entry = None
    popup_results = []

# SPIL-LOGIK - Kriterier og validering

# Alle mulige kriterier som sange kan skal matcher
CRITERIA_OPTIONS = [
    "Name with >10 letters",
    "Name with <=10 letters",
    "Explicit",
    "Not explicit",
    "Spotify popularity rating >= 50",
    "Spotify popularity rating < 50",
    "Album tracks > 5",
    "Album tracks <= 5",
    "Song name starts with A"
]

# Gem de valgte kriterier for hver kolonne og hver række
# Disse bliver opdateres når spillet starter eller nulstilles
col_criteria = [None] * 3
row_criteria = [None] * 3

def choose_criteria():
    """
    Vælger tilfældige kriterier for kolonne og række.
    Sikrer at der ikke er modsigende kriterier (f.eks. >10 og <=10).
    """
    # Definer hvilke kriterier der ikke kan bruges samtidigt
    CONTRADICTORY = {
        ("Name with >10 letters", "Name with <=10 letters"),
        ("Explicit", "Not explicit"),
        ("Spotify popularity rating >= 50", "Spotify popularity rating < 50"),
        ("Album tracks > 5", "Album tracks <= 5"),
    }

    def is_contradict(a, b):
        # Tjek om to kriterier er modsigende
        return (a, b) in CONTRADICTORY or (b, a) in CONTRADICTORY

    # Kopier listen over alle kriterier
    pool = CRITERIA_OPTIONS.copy()
    
    # Forsøg at finde 6 kriterier uden modsigelser
    attempts_local = 0
    while True:
        attempts_local += 1
        # Bland listen tilfældigt
        random.shuffle(pool)
        # Tag de første 6 kriterier
        chosen = pool[:6]
        # De første 3 bliver kolonne-kriterier
        cols = chosen[:3]
        # De sidste 3 bliver række-kriterier
        rows = chosen[3:6]
        
        # Tjek om der er nogen modsigelser
        bad = False
        for a in cols:
            for b in rows:
                if is_contradict(a, b):
                    bad = True
                    break
            if bad:
                break
        
        # Hvis ingen modsigelser, eller hvis der er  forsøgt for mange gange
        if not bad or attempts_local > 100:
            # Acceptér denne kombination
            break

    # Gem kriterier og opdater labelerne på skærmen
    for i in range(3):
        col_criteria[i] = cols[i]
        row_criteria[i] = rows[i]
        col_title_labels[i].config(text=col_criteria[i])
        row_title_labels[i].config(text=row_criteria[i])

# Initialisér spillet med tilfældige kriterier
choose_criteria()

def evaluate_criterion(track, criterion):
    """
    Tjekker om en sang opfylder et bestemt kriterium.

        track: Sangdata fra Spotify
        criterion: Et kriterium string (f.eks. "Name with >10 letters")
        
    returnerer:
        bool: True hvis sangen opfylder kriteriet, False ellers
    """
    # Hvis der er ingen sang eller kriterium, altid return True (accepter det)
    if not track or not criterion or criterion == "Any":
        return True
    
    # Hent data fra sangen som vi skal tjekke
    name = track.get("name", "")
    explicit = track.get("explicit", False)
    popularity = track.get("popularity") if track.get("popularity") is not None else 0
    album = track.get("album", {})
    total_tracks = album.get("total_tracks") if album.get("total_tracks") is not None else 0

    # Tjek hvert muligt kriterium
    if criterion == "Name with >10 letters":
        return len(name) > 10
    if criterion == "Name with <=10 letters":
        return len(name) <= 10
    if criterion == "Explicit":
        return bool(explicit)
    if criterion == "Not explicit":
        return not bool(explicit)
    if criterion == "Spotify popularity rating >= 50":
        return int(popularity) >= 50
    if criterion == "Spotify popularity rating < 50":
        return int(popularity) < 50
    if criterion == "Album tracks > 5":
        return int(total_tracks) > 5
    if criterion == "Album tracks <= 5":
        return int(total_tracks) <= 5
    if criterion == "Starts with A":
        return name.lower().startswith("a")
    # Hvis kritieriet ikke blev fundet, acceptér det (default True)
    return True

# FORSØG OG SPIL-STATUS

# Maksimalt antal forsøg spilleren får
max_attempts = 10
# Antal forsøg som er blevet lavet indtil nu
attempts = 0

# Opret label som viser antallet af forsøg
attempts_var = StringVar(value=f"Attempts: {attempts}/{max_attempts}")
attempts_lbl = ttk.Label(mainframe, textvariable=attempts_var)
attempts_lbl.grid(row=5, column=0, columnspan=2, sticky=W, pady=(6,0))


def update_status_labels():
    """
    Opdaterer skærmen til at vise det aktuelle antal forsøg.
    """
    attempts_var.set(f"Attempts: {attempts}/{max_attempts}")


def check_board():
    """
    Tjekker hele gitteret efter at spilleren har brugt alle forsøg.
    Fjerner sange som ikke opfylder kriterierne.
    Deaktiverer alle søgefelter og viser resultat.
    """
    # Tæl hvor mange sange der matchede og blev fjernet
    removed = 0
    matched = 0
    
    # Tjek hver celle i 3x3 gitteret
    for r in range(3):
        for c in range(3):
            track = chosenSongs[r][c]
            # Hvis cellen er tom, skip den
            if not track:
                continue
            
            # Hent kriterier for denne celle
            col_req = col_criteria[c]
            row_req = row_criteria[r]
            # Tjek om sangen opfylder begge krav
            ok_col = evaluate_criterion(track, col_req)
            ok_row = evaluate_criterion(track, row_req)
            
            if not (ok_col and ok_row):
                # Sangen passer ikke - fjern den
                chosenSongs[r][c] = None
                e = entry_widgets.get((r, c))
                if e:
                    e.delete(0, END)
                removed += 1
            else:
                # Sangen passer - tæl den som matched
                matched += 1

    # Deaktivér alle søgefelter så spilleren ikke kan ændre mere
    for ent in entry_widgets.values():
        ent.config(state='disabled')

    messagebox.showinfo("Game Over", f"Check finished. Matched: {matched}, Removed: {removed}.")


def reset_game():
    """
    Nulstiller spillet til startposition.
    Rydder alle sange, giver nye tilfældige kriterier, 
    og genopretter søgefelternes funktionalitet.
    """
    global attempts
    # Nulstil antal forsøg
    attempts = 0
    update_status_labels()
    
    # Ryd alle valgte sange fra gitteret
    for r in range(3):
        for c in range(3):
            chosenSongs[r][c] = None
            e = entry_widgets.get((r, c))
            if e:
                # Aktivér søgefeltet igen (remove 'disabled' tilstand)
                e.config(state='normal')
                # Ryd teksten i søgefeltet
                e.delete(0, END)
    
    # Vælg nye tilfældige kriterier for det nye spil
    choose_criteria()


# GUI-ELEMENTER

# Opret "Reset game" knap som starter et nyt spil
reset_btn = ttk.Button(mainframe, text="Reset game", command=reset_game)
reset_btn.grid(row=6, column=2, columnspan=2, pady=(8,0), sticky=E)

# Start Tkinter hovedloop, som kører hele programmet
root.mainloop()