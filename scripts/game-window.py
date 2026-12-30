#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""game-window.py <display> <process> <appid> [seconds]: marks the windows of a process as belonging to a Steam entry.

gamescope shows in Game Mode only windows that belong to the entry being played, and it does not even list the others. So the
window is looked for on the display itself, by the process number that SDL writes on it, and gets the property STEAM_GAME.
Goes on for a while after the first one, in case the emulator makes its window anew."""
import ctypes as C, os, sys, time

W, P, L = C.c_ulong, C.c_void_p, C.c_long
X = C.CDLL("libX11.so.6")
X.XOpenDisplay.restype, X.XOpenDisplay.argtypes = P, [C.c_char_p]
X.XDefaultRootWindow.restype, X.XDefaultRootWindow.argtypes = W, [P]
X.XInternAtom.restype, X.XInternAtom.argtypes = W, [P, C.c_char_p, C.c_int]
X.XQueryTree.argtypes = [P, W, C.POINTER(W), C.POINTER(W), C.POINTER(C.POINTER(W)), C.POINTER(C.c_uint)]
X.XGetWindowProperty.argtypes = [P, W, W, L, L, C.c_int, W, C.POINTER(W), C.POINTER(C.c_int), C.POINTER(W), C.POINTER(W),
                                 C.POINTER(C.POINTER(W))]
X.XChangeProperty.argtypes = [P, W, W, W, C.c_int, C.c_int, C.POINTER(W), C.c_int]
X.XFree.argtypes = X.XCloseDisplay.argtypes = [P]
X.XSync.argtypes = [P, C.c_int]
CARDINAL = 6
# A window may go away between two questions; that must not end the program.
quiet = C.CFUNCTYPE(C.c_int, P, P)(lambda *_: 0)
X.XSetErrorHandler(quiet)


def number(d, w, atom):
    kind, bits, n, rest, data = W(), C.c_int(), W(), W(), C.POINTER(W)()
    if X.XGetWindowProperty(d, w, atom, 0, 1, 0, CARDINAL, kind, bits, n, rest, data) or not data:
        return None
    value = data[0] & 0xFFFFFFFF if n.value else None  # Xlib hands large numbers out as negative ones
    X.XFree(data)
    return value


def windows(d, w, depth=0):
    root, parent, kids, n = W(), W(), C.POINTER(W)(), C.c_uint()
    if not X.XQueryTree(d, w, root, parent, kids, n):
        return
    found = [kids[i] for i in range(n.value)]
    if kids:
        X.XFree(kids)
    for k in found:
        yield k
        if depth < 2:
            yield from windows(d, k, depth + 1)


def main():
    display, pid, app = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    end = time.monotonic() + float(sys.argv[4] if len(sys.argv) > 4 else 300)
    d = None
    seen = False
    while time.monotonic() < end and os.path.exists(f"/proc/{pid}"):
        d = d or X.XOpenDisplay(display.encode())
        if d:
            of_process, of_entry = (X.XInternAtom(d, a, 0) for a in (b"_NET_WM_PID", b"STEAM_GAME"))
            for w in windows(d, X.XDefaultRootWindow(d)):
                if number(d, w, of_process) == pid and number(d, w, of_entry) != app:
                    X.XChangeProperty(d, w, of_entry, CARDINAL, 32, 0, C.byref(W(app)), 1)
                    X.XSync(d, 0)
                    seen = True
                    print(f"game mode: window {w:#x} of process {pid} belongs to entry {app}", flush=True)
        time.sleep(0.5)
    if not seen:
        print(f"game mode: no window of process {pid} on {display}" + ("" if d else ", which does not open"), flush=True)
    return 0 if seen else 1


sys.exit(main())
