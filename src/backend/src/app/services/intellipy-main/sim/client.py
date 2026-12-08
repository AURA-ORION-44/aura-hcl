"""Client : se connecte au moniteur (simulé ou réel), trace les courbes et affiche les valeurs.

    python simple/client.py                               # tout afficher
    python simple/client.py --show ECG-II Pleth ART HR    # seulement ce qui est demandé
    python simple/client.py --save out.png --duration 8   # image, sans fenêtre
"""

import argparse
import sys
import threading
import time
from collections import defaultdict, deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from intellipy.client import IntellivueClient  # noqa: E402

WAVE_CLASS = "NOM_MOC_VMO_METRIC_SA_RT"  # courbes
NUM_CLASS = "NOM_MOC_VMO_METRIC_NU"      # valeurs numériques (FC, SpO2, PA...)
WINDOW = 8.0  # secondes de courbe affichées

t_buf = defaultdict(deque)  # handle -> temps
v_buf = defaultdict(deque)  # handle -> valeurs
numbers = defaultdict(dict)  # handle -> {"": valeur} ou {"SYS": .., "DIA": .., "MEAN": ..}


def receive(client):
    """Thread réseau : range ce qui arrive dans les tampons."""
    for s in client.stream(classes=[WAVE_CLASS, NUM_CLASS]):
        if s["kind"] == "wave" and s["sampling_rate"]:  # sans fréquence : description pas encore reçue, valeurs brutes
            t_buf[s["handle"]].extend(s["time"])
            v_buf[s["handle"]].extend(s["wave"])
        elif s["kind"] == "numeric":
            part = s["label"].rsplit("_", 1)[-1]  # une PA arrive en 3 morceaux : ..._SYS, _DIA, _MEAN
            numbers[s["handle"]][part if part in ("SYS", "DIA", "MEAN") else ""] = s["value"]


def fmt(x):
    return f"{x:.0f}" if isinstance(x, (int, float)) else "--"


def numbers_text(signals):
    """Une ligne par numérique : « HR 72 bpm », « NBP 120/80 (93) mmHg »..."""
    lines = []
    for sig in signals:
        v = numbers.get(sig.handle)
        if not v:
            continue
        unit = str(sig.unit or "").replace("NOM_DIM_", "").split(" (")[0]
        shown = f"{fmt(v.get('SYS'))}/{fmt(v.get('DIA'))} ({fmt(v.get('MEAN'))})" if "SYS" in v else fmt(v.get(""))
        lines.append(f"{sig.label_string or sig.label}  {shown} {unit}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--show", nargs="+", help="noms des courbes / valeurs à afficher (défaut : tout)")
    parser.add_argument("--save", help="enregistre une image PNG puis quitte")
    parser.add_argument("--duration", type=float, default=8.0, help="durée avant --save")
    args = parser.parse_args()

    import matplotlib
    if args.save:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation

    client = IntellivueClient("udp")
    print("En attente du moniteur...")
    client.associate()
    signals = client.enumerate(classes=[WAVE_CLASS, NUM_CLASS])
    waves = [s for s in signals if s.kind == "wave"]
    nums = [s for s in signals if s.kind == "numeric"]
    print("Courbes disponibles   :", ", ".join(w.label_string for w in waves))
    print("Valeurs disponibles   :", ", ".join(n.label_string for n in nums))
    if args.show:  # sélection par nom : "ART" donne la courbe ET les valeurs de la PA
        waves = [w for w in waves if w.label_string in args.show]
        nums = [n for n in nums if n.label_string in args.show]
    if not waves:
        sys.exit("Aucune courbe sélectionnée : vérifie les noms avec la liste ci-dessus.")
    client.set_wave_priority(waves)  # le moniteur n'envoie que les courbes demandées
    threading.Thread(target=receive, args=(client,), daemon=True).start()

    fig, axes = plt.subplots(len(waves), 1, sharex=True, squeeze=False, figsize=(13, 1.8 * len(waves) + 1))
    fig.subplots_adjust(right=0.70)
    lines = {}
    for axis, wave in zip(axes[:, 0], waves):
        (lines[wave.handle],) = axis.plot([], [])
        axis.set_ylabel(wave.label_string or str(wave.label))
    box = fig.text(0.72, 0.5, "", va="center", fontsize=13, family="monospace")

    def update(_=None):
        for axis, wave in zip(axes[:, 0], waves):
            t, v = list(t_buf[wave.handle]), list(v_buf[wave.handle])
            if not t:
                continue
            keep = [i for i, x in enumerate(t) if x >= t[-1] - WINDOW]
            lines[wave.handle].set_data([t[i] for i in keep], [v[i] for i in keep])
            axis.set_xlim(t[-1] - WINDOW, t[-1])
            axis.relim()
            axis.autoscale_view(scalex=False)
        box.set_text(numbers_text(nums))
        for h in t_buf:  # ne garde pas plus que 2 fenêtres en mémoire
            while len(t_buf[h]) > 1 and t_buf[h][0] < t_buf[h][-1] - 2 * WINDOW:
                t_buf[h].popleft()
                v_buf[h].popleft()

    if args.save:
        time.sleep(args.duration)
        update()
        fig.savefig(args.save, dpi=100)
        print("image enregistrée :", args.save)
    else:
        anim = FuncAnimation(fig, update, interval=50, cache_frame_data=False)  # noqa: F841
        plt.show()
    client.close()


if __name__ == "__main__":
    main()
