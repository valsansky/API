from projekt import get_track

from tkinter import *
from tkinter import ttk

root = Tk() #set up main window
root.title("projekt") #title

mainframe = ttk.Frame(root, padding="3 3 12 12")
mainframe.grid(column=0, row=0, sticky=(N,W,E,S))
root.columnconfigure(0, weight=1)
root.rowconfigure(0, weight=1)

## kør main loop
root.mainloop()

# Get a specific track
#track = get_track("0HnEZr1bKBTDSpfx8ybVeM")  # example track ID
#print(track["name"], track["artists"][0]["name"])