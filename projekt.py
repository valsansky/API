import requests
import numpy as np
from auth import get_token

from tkinter import *
from tkinter import ttk
from tkinter import messagebox

BASE_URL = "https://api.spotify.com/v1"

def get_track(track_id):
    token = get_token()
    headers = {"Authorization": f"Bearer {token}"}

    response = requests.get(f"{BASE_URL}/tracks/{track_id}", headers=headers)

    if response.status_code != 200:
        raise Exception(f"Spotify API error: {response.status_code} - {response.text}")

    return response.json()

#search endpoint helper
def search_tracks(query, limit=5):
    token = get_token()
    headers = {"Authorization": f"Bearer {token}"}
    params = {"q": query, "type": "track", "limit": limit}
    response = requests.get(f"{BASE_URL}/search", headers=headers, params=params)
    if response.status_code != 200:
        raise Exception(f"Spotify API error: {response.status_code} - {response.text}")
    return response.json().get("tracks", {}).get("items", [])

#initialize chosenSongs as 3x3 grid
chosenSongs = [[None for _ in range(3)] for _ in range(3)]

root = Tk() #Set up main window
root.title("projekt") #Title

mainframe = ttk.Frame(root, padding="6 6 12 12")
mainframe.grid(column=0, row=0, sticky=(N,W,E,S))
root.columnconfigure(0, weight=1)
root.rowconfigure(0, weight=1)

#UI state
entry_widgets = {}      # (r,c) -> Entry
entry_coords = {}       # Entry widget -> (r,c)
search_after_ids = {}   # Entry widget -> after id (for debounce)
popup = None            # current Listbox popup
popup_entry = None      # entry associated with popup
popup_results = []      # results shown in popup

#parametre for krav
colors = ["rød","grøn","blå"]
albumSange = [str((i+1)*5) for i in range(3)]
årstal = [str(1990+i*5) for i in range(8)]
letters = [chr(ord("a")+i) for i in range(26)]

requirements = [
    "Album cover indeholder " + np.random.choice(colors),
    "Album med " + np.random.choice(["over", "under"]) + " " + np.random.choice(albumSange) + " sange",
    "Album udgevet " + np.random.choice(["før", "efter"]) + " år " + np.random.choice(årstal),
    "Sang har" + np.random.choice(["", " ikke"]) + " Explicit mark",
    "Spotify popularity rating " + np.random.choice(["over", "under"]) + " 50",
    "Album navn starter med",
    "frikort",
    "frikort",
    "frikort"
]

possibleRequirements = [_ for _ in requirements]

currentRequirements = []

print(currentRequirements)

# Titles for columns (A..I) and rows (1..3)
col_titles = [chr(ord('A')+i) for i in range(3)]
row_titles = [str(i+1) for i in range(3)]

# Create title label widgets (their text will be replaced with random criteria)
col_title_labels = []
row_title_labels = []
for c, title in enumerate(col_titles):
    lbl = ttk.Label(mainframe, text=title, anchor="center", width=18)
    lbl.grid(row=0, column=c+1, padx=2, pady=2, sticky=(W,E))
    col_title_labels.append(lbl)

# Create row titles and 3x3 Entry grid
for r in range(3):
    # row title on the left (wider to display criterion)
    rlbl = ttk.Label(mainframe, text=row_titles[r], anchor="center", width=28)
    rlbl.grid(row=r+1, column=0, padx=2, pady=2, sticky=(W,E))
    row_title_labels.append(rlbl)
    for c in range(3):
        e = ttk.Entry(mainframe, width=28)
        e.grid(row=r+1, column=c+1, padx=2, pady=2, sticky=(W,E))
        entry_widgets[(r,c)] = e
        entry_coords[e] = (r,c)

        def on_focus_in(event, ent=e):
            # clear popup when focusing a new entry
            hide_popup()

        def schedule_search(event, ent=e):
            # Debounce: cancel previous scheduled search for this entry
            aid = search_after_ids.get(ent)
            if aid:
                ent.after_cancel(aid)
            # schedule search in 400ms
            search_after_ids[ent] = ent.after(400, lambda e=ent: do_search(e))

        def on_return(event, ent=e):
            # If popup visible, select first item
            if popup and popup.size() > 0:
                select_popup_index(0)

        e.bind("<FocusIn>", on_focus_in)
        e.bind("<KeyRelease>", schedule_search)
        e.bind("<Return>", on_return)

def do_search(entry_widget):
    # perform a Spotify search for the text in entry_widget
    query = entry_widget.get().strip()
    if not query:
        hide_popup()
        return
    try:
        results = search_tracks(query, limit=6)
    except Exception as ex:
        # could log or show error; for now hide popup
        hide_popup()
        return
    show_popup_for_entry(entry_widget, results)

def show_popup_for_entry(entry_widget, results):
    global popup, popup_entry, popup_results
    hide_popup()
    if not results:
        return
    popup_entry = entry_widget
    popup_results = results

    # create a Toplevel popup with a Listbox
    popup = Toplevel(root)
    popup.wm_overrideredirect(True)
    listbox = Listbox(popup, width=60, height=min(6, len(results)))
    listbox.pack(side=LEFT, fill=BOTH, expand=True)
    scrollbar = Scrollbar(popup, orient=VERTICAL, command=listbox.yview)
    scrollbar.pack(side=RIGHT, fill=Y)
    listbox.config(yscrollcommand=scrollbar.set)

    # populate listbox with "name - artist"
    for item in results:
        name = item.get("name", "")
        artist = item.get("artists", [{}])[0].get("name", "")
        listbox.insert(END, f"{name} — {artist}")

    # position popup under the entry widget
    x = entry_widget.winfo_rootx()
    y = entry_widget.winfo_rooty() + entry_widget.winfo_height()
    popup.geometry(f"+{x}+{y}")

    # bindings
    def on_select(evt):
        sel = listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        select_popup_index(idx)

    def on_double(evt):
        on_select(evt)

    def on_escape(evt):
        hide_popup()

    listbox.bind("<<ListboxSelect>>", on_select)
    listbox.bind("<Double-Button-1>", on_double)
    listbox.bind("<Escape>", on_escape)
    listbox.focus_set()

def select_popup_index(idx):
    global popup, popup_entry, popup_results
    try:
        track = popup_results[idx]
    except Exception:
        return
    # save in chosenSongs[y][x] where y is row, x is column
    coords = entry_coords.get(popup_entry)
    if coords:
        r, c = coords
        # validate immediately against both column and row criteria
        col_req = col_criteria[c]
        row_req = row_criteria[r]
        ok_col = evaluate_criterion(track, col_req)
        ok_row = evaluate_criterion(track, row_req)
        if ok_col and ok_row:
            chosenSongs[r][c] = track
            # set entry text to chosen song display
            name = track.get("name", "")
            artist = track.get("artists", [{}])[0].get("name", "")
            popup_entry.delete(0, END)
            popup_entry.insert(0, f"{name} — {artist}")
        else:
            # clear cell immediately if it doesn't match both
            chosenSongs[r][c] = None
            popup_entry.delete(0, END)
    hide_popup()
    # count this as a guess/attempt
    global attempts
    attempts += 1
    update_status_labels()
    # if max attempts reached, auto-check
    if attempts >= max_attempts:
        check_board()

def hide_popup():
    global popup, popup_entry, popup_results
    if popup:
        try:
            popup.destroy()
        except Exception:
            pass
    popup = None
    popup_entry = None
    popup_results = []
"""
# optional: a simple button to print chosenSongs for debugging
def print_chosen():
    for r in range(3):
        row = []
        for c in range(3):
            t = chosenSongs[r][c]
            if t:
                row.append(f"{t.get('name')} — {t.get('artists',[{}])[0].get('name')}")
            else:
                row.append("None")
        print(row)

print_btn = ttk.Button(mainframe, text="Print chosenSongs", command=print_chosen)
print_btn.grid(row=10, column=0, columnspan=10, pady=(8,0))
"""
# --- Game criteria and UI controls ---
# Define available criteria options (exclude 'Any' for random assignment)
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

# store selected criteria for rows and columns (will be randomized)
col_criteria = [None] * 3
row_criteria = [None] * 3

import random

def randomize_criteria():
    # avoid contradictory intersections (e.g., Name with >10 letters vs odd)
    CONTRADICTORY = {
        ("Name with >10 letters", "Name with <=10 letters"),
        ("Explicit", "Not explicit"),
        ("Spotify popularity rating >= 50", "Spotify popularity rating < 50"),
        ("Album tracks > 5", "Album tracks <= 5"),
    }

    def is_contradict(a, b):
        return (a, b) in CONTRADICTORY or (b, a) in CONTRADICTORY

    pool = CRITERIA_OPTIONS.copy()
    # keep trying until we find a set where no column-row pair is contradictory
    attempts_local = 0
    while True:
        attempts_local += 1
        random.shuffle(pool)
        chosen = pool[:6]
        cols = chosen[:3]
        rows = chosen[3:6]
        bad = False
        for a in cols:
            for b in rows:
                if is_contradict(a, b):
                    bad = True
                    break
            if bad:
                break
        if not bad or attempts_local > 100:
            # accept even if not perfect after many tries
            break

    for i in range(3):
        col_criteria[i] = cols[i]
        row_criteria[i] = rows[i]
        col_title_labels[i].config(text=col_criteria[i])
        row_title_labels[i].config(text=row_criteria[i])

# initialize random criteria
randomize_criteria()


def evaluate_criterion(track, criterion):
    if not track or not criterion or criterion == "Any":
        return True
    name = track.get("name", "")
    explicit = track.get("explicit", False)
    popularity = track.get("popularity") if track.get("popularity") is not None else 0
    album = track.get("album", {})
    total_tracks = album.get("total_tracks") if album.get("total_tracks") is not None else 0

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
    return True


# Guessing / attempts state
max_attempts = 10
attempts = 0

# UI label for attempts
attempts_var = StringVar(value=f"Attempts: {attempts}/{max_attempts}")
attempts_lbl = ttk.Label(mainframe, textvariable=attempts_var)
attempts_lbl.grid(row=5, column=0, columnspan=2, sticky=W, pady=(6,0))


def update_status_labels():
    attempts_var.set(f"Attempts: {attempts}/{max_attempts}")


def check_board():
    """Evaluate all chosen songs against their row & column criteria.
    Non-matching songs are removed. This runs automatically after max attempts.
    """
    removed = 0
    matched = 0
    for r in range(3):
        for c in range(3):
            track = chosenSongs[r][c]
            if not track:
                continue
            col_req = col_criteria[c]
            row_req = row_criteria[r]
            ok_col = evaluate_criterion(track, col_req)
            ok_row = evaluate_criterion(track, row_req)
            if not (ok_col and ok_row):
                # remove
                chosenSongs[r][c] = None
                e = entry_widgets.get((r, c))
                if e:
                    e.delete(0, END)
                removed += 1
            else:
                matched += 1

    # disable entries after final check
    for ent in entry_widgets.values():
        ent.config(state='disabled')

    messagebox.showinfo("Game Over", f"Check finished. Matched: {matched}, Removed: {removed}.")


def reset_game():
    global attempts
    attempts = 0
    update_status_labels()
    # clear chosen songs and re-enable entries
    for r in range(3):
        for c in range(3):
            chosenSongs[r][c] = None
            e = entry_widgets.get((r, c))
            if e:
                e.config(state='normal')
                e.delete(0, END)
    # pick new random criteria
    randomize_criteria()


reset_btn = ttk.Button(mainframe, text="Reset game", command=reset_game)
reset_btn.grid(row=6, column=2, columnspan=2, pady=(8,0), sticky=E)

# start the Tk main loop
root.mainloop()