"""Faux moniteur IntelliVue : expose toutes les courbes et valeurs de base (sinus / constantes).

    python simple/server.py

C'est le client qui choisit ce qu'il veut recevoir. Pas géré : alarmes, démographie, plusieurs clients.
"""

import math
import socket
import time
from datetime import datetime

import wire

DATA_PORT = 24105      # port où le moniteur reçoit les requêtes du client
ANNOUNCE = ("127.0.0.1", 24005)  # où le moniteur s'annonce (un vrai moniteur diffuse)
TICKS = wire.TICKS_PER_SECOND
BLOCK = 2048 / TICKS          # 256 ms : un bloc de courbe
NUMERIC_CYCLE = 8192 / TICKS  # ~1 s : un envoi de numériques
CLOCK_BASE = 0x0D58B800       # origine arbitraire de l'horloge relative
CLASS_WAVE = "NOM_MOC_VMO_METRIC_SA_RT"
CLASS_NUM = "NOM_MOC_VMO_METRIC_NU"

MMHG, BPM, PERCENT, MV, OHM, DEGC, NONE = 3872, 2720, 544, 4274, 4288, 6048, 0  # unités (UNITTypes.txt)
BITS = 12  # les échantillons de courbe sont des entiers 12 bits


def label(scada_name):
    """Code de label d'un signal : 00 02 + code SCADA (voir PhysioLabels.txt)."""
    return b"\x00\x02" + wire.scada(scada_name)


# Courbes : valeur = offset + amp * sin(2*pi*freq*t), plage physique low..high.
# (handle = identifiant unique, name = nom que le client verra, rate = Hz, freq = Hz du sinus)
def wave(handle, name, scada, rate, freq, offset, amp, low, high, unit):
    return dict(handle=handle, name=name, scada=scada, rate=rate, freq=freq, offset=offset, amp=amp,
                low=low, high=high, unit=unit, label=label(scada))


WAVES = [
    wave(681, "ECG-I",   "NOM_ECG_ELEC_POTL_I",   250.0, 1.2,  0.0, 0.8, -1.5, 1.5, MV),
    wave(686, "ECG-II",  "NOM_ECG_ELEC_POTL_II",  250.0, 1.2,  0.0, 1.0, -1.5, 1.5, MV),
    wave(687, "ECG-III", "NOM_ECG_ELEC_POTL_III", 250.0, 1.2,  0.0, 0.6, -1.5, 1.5, MV),
    wave(986, "Pleth",   "NOM_PLETH",             125.0, 1.2,  0.5, 0.4,  0.0, 1.2, NONE),
    wave(696, "Resp",    "NOM_RESP",               62.5, 0.25, 1.0, 0.5,  0.0, 2.0, OHM),
    wave(1001, "ART",    "NOM_PRESS_BLD_ART_ABP", 125.0, 1.2, 90.0, 30.0, 0.0, 200.0, MMHG),
    wave(1003, "CVP",    "NOM_PRESS_BLD_VEN_CENT", 125.0, 1.2, 8.0, 3.0, -5.0, 30.0, MMHG),
    wave(1002, "CO2",    "NOM_AWAY_CO2",           62.5, 0.25, 19.0, 19.0, 0.0, 60.0, MMHG),
]


# Numériques : une ou plusieurs valeurs (une PA = systolique, diastolique, moyenne).
# `value(t)` donne les valeurs au temps t (secondes) ; `parts` les types de mesure correspondants.
def numeric(handle, name, base, parts, unit, value):
    return dict(handle=handle, name=name, base=base, parts=parts, unit=unit, value=value, label=label(base))


NUMERICS = [
    numeric(33459, "HR", "NOM_ECG_CARD_BEAT_RATE", ["NOM_ECG_CARD_BEAT_RATE"], BPM,
            lambda t: (round(72 + 3 * math.sin(2 * math.pi * t / 30)),)),
    numeric(33749, "SpO2", "NOM_PULS_OXIM_SAT_O2", ["NOM_PULS_OXIM_SAT_O2"], PERCENT,
            lambda t: (97 + round(math.sin(2 * math.pi * t / 40)),)),
    numeric(33466, "RR", "NOM_RESP_RATE", ["NOM_RESP_RATE"], 2784, lambda t: (15,)),
    # PNI : discontinue, une nouvelle mesure toutes les 30 s.
    numeric(33386, "NBP", "NOM_PRESS_BLD_NONINV",
            ["NOM_PRESS_BLD_NONINV_SYS", "NOM_PRESS_BLD_NONINV_DIA", "NOM_PRESS_BLD_NONINV_MEAN"], MMHG,
            lambda t: (120 + 2 * (int(t // 30) % 3), 80, 93)),
    numeric(33396, "ART", "NOM_PRESS_BLD_ART_ABP",
            ["NOM_PRESS_BLD_ART_ABP_SYS", "NOM_PRESS_BLD_ART_ABP_DIA", "NOM_PRESS_BLD_ART_ABP_MEAN"], MMHG,
            lambda t: (120, 60, 80)),
    numeric(33406, "CVP", "NOM_PRESS_BLD_VEN_CENT", ["NOM_PRESS_BLD_VEN_CENT_MEAN"], MMHG, lambda t: (8,)),
    numeric(33900, "EtCO2", "NOM_AWAY_CO2_ET", ["NOM_AWAY_CO2_ET"], MMHG, lambda t: (38,)),
    numeric(33800, "Temp", "NOM_TEMP", ["NOM_TEMP"], DEGC,
            lambda t: (round(36.8 + 0.1 * math.sin(2 * math.pi * t / 300), 1),)),
]


def samples(wave, block):
    """Les échantillons (entiers bruts) du bloc n° `block` de cette courbe."""
    n = round(wave["rate"] * BLOCK)
    top = (1 << BITS) - 1
    out = []
    for i in range(n):
        t = (block * n + i) / wave["rate"]
        y = wave["offset"] + wave["amp"] * math.sin(2 * math.pi * wave["freq"] * t)
        out.append(min(max(round((y - wave["low"]) / (wave["high"] - wave["low"]) * top), 0), top))
    return out


def encode_wave(wave, block=None):
    """Objet « courbe ». block=None : description ; sinon : les valeurs du bloc."""
    avas = []
    if block is None:
        avas += [
            wire.ava(wire.oid("NOM_ATTR_ID_HANDLE"), wire.u16(wave["handle"])),
            wire.ava(wire.oid("NOM_ATTR_ID_TYPE"), wire.type_id(CLASS_WAVE)),
            wire.ava(wire.oid("NOM_ATTR_METRIC_SPECN"),
                     wire.u32(2048) + wire.key("MetricCategory", "AUTO_MEASUREMENT")
                     + wire.u16(0x4280) + b"\x00\x00" + wire.u16(0)),
            wire.ava(wire.oid("NOM_ATTR_SA_SPECN"),
                     wire.u16(round(wave["rate"] * BLOCK)) + bytes([16, BITS]) + wire.key("SaFlags", "SMOOTH_CURVE")),
            wire.ava(wire.oid("NOM_ATTR_TIME_PD_SAMP"), wire.u32(round(TICKS / wave["rate"]))),
            wire.ava(wire.oid("NOM_ATTR_ID_LABEL"), wave["label"]),
            wire.ava(wire.oid("NOM_ATTR_ID_LABEL_STRING"), wire.string(wave["name"])),
            wire.ava(wire.oid("NOM_ATTR_UNIT_CODE"), wire.u16(wave["unit"])),
            wire.ava(wire.oid("NOM_ATTR_METRIC_STAT"), wire.u16(0)),
            wire.ava(wire.oid("NOM_ATTR_SCALE_SPECN_I16"),
                     wire.float_type(wave["low"]) + wire.float_type(wave["high"]) + wire.u16(0) + wire.u16((1 << BITS) - 1)),
        ]
    else:
        raw = b"".join(wire.u16(v) for v in samples(wave, block))
        entry = wire.scada(wave["scada"]) + wire.key("MeasurementState", "DEMO_DATA") + wire.u16(len(raw)) + raw
        avas.append(wire.ava(wire.oid("NOM_ATTR_SA_VAL_OBS"), entry))
    return wire.observation(wave["handle"], avas)


def encode_numeric(num, t, full=False):
    """Objet « numérique ». full=True : avec sa description (1er envoi)."""
    state = wire.key("MeasurementState", "DEMO_DATA")
    entries = [wire.scada(p) + state + wire.u16(num["unit"]) + wire.float_type(v)
               for p, v in zip(num["parts"], num["value"](t))]
    compound = len(entries) > 1
    if compound:
        body = b"".join(entries)
        observed = wire.ava(wire.oid("NOM_ATTR_NU_CMPD_VAL_OBS"), wire.u16(len(entries)) + wire.u16(len(body)) + body)
    else:
        observed = wire.ava(wire.oid("NOM_ATTR_NU_VAL_OBS"), entries[0])
    avas = []
    if full:
        avas += [
            wire.ava(wire.oid("NOM_ATTR_ID_HANDLE"), wire.u16(num["handle"])),
            wire.ava(wire.oid("NOM_ATTR_ID_TYPE"), wire.type_id(CLASS_NUM)),
            wire.ava(wire.oid("NOM_ATTR_METRIC_SPECN"),
                     wire.u32(8192) + wire.key("MetricCategory", "AUTO_MEASUREMENT") + wire.u16(0x4280)
                     + bytes([1 if compound else 0, len(entries) if compound else 0]) + wire.u16(0)),
            wire.ava(wire.oid("NOM_ATTR_ID_LABEL"), num["label"]),
            wire.ava(wire.oid("NOM_ATTR_ID_LABEL_STRING"), wire.string(num["name"])),
            wire.ava(wire.oid("NOM_ATTR_UNIT_CODE"), wire.u16(num["unit"])),
            wire.ava(wire.oid("NOM_ATTR_METRIC_STAT"), wire.u16(0)),
        ]
    avas.append(observed)
    return wire.observation(num["handle"], avas)


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sock.bind(("0.0.0.0", DATA_PORT))
    sock.settimeout(0.005)

    start = time.monotonic()
    ticks = lambda s: (CLOCK_BASE + int(s * TICKS)) & 0xFFFFFFFF  # noqa: E731
    send = lambda data, to: sock.sendto(data, to)  # noqa: E731

    client = None   # adresse du client associé
    priority = []   # codes des courbes demandées
    subs = {}       # classe d'objets -> abonnement {invoke_id, poll_number, expires, next, seq}
    last_announce = 0.0

    def reply(cls, sub, model_time, objects):
        sub["seq"] += 1
        send(wire.poll_reply(sub["invoke_id"], sub["poll_number"], sub["seq"], ticks(model_time),
                             datetime.now(), cls, objects), client)

    print(f"Moniteur simulé sur UDP {DATA_PORT} -- courbes : {[w['name'] for w in WAVES]}"
          f" -- numériques : {[n['name'] for n in NUMERICS]}  (Ctrl-C pour arrêter)")

    try:
        while True:
            now = time.monotonic()
            model = now - start

            try:
                data, addr = sock.recvfrom(4096)
            except Exception as e:
                data = None
                print(f"Error with reception : {e}")

            if data:
                req = wire.Request(data)
                if req.kind == "association_request":
                    client, priority, subs = addr, [], {}
                    granted = wire.parse_poll_profile_ext(data) & (0x80000000 | 0x08000000)
                    send(wire.association_response(granted), client)
                    send(wire.mds_create_event(ticks(model), datetime.now()), client)
                    print("client associé :", addr[0])
                elif client and addr[0] == client[0]:
                    client = addr
                    if req.kind in ("release_request", "abort"):
                        if req.kind == "release_request":
                            send(wire.release_response(), client)
                        print("client parti")
                        client, subs = None, {}
                    elif req.kind == "set_priority_list":
                        priority = wire.parse_priority_list(data)
                        send(wire.set_priority_reply(req.invoke_id, priority), client)
                    elif req.kind == "extended_poll":
                        cls = wire._codec.DataKeys["OIDType"].get(req.object_class)
                        sub = dict(invoke_id=req.invoke_id, poll_number=req.poll_number, seq=0,
                                   expires=now + req.duration_ticks / TICKS)
                        if cls == CLASS_WAVE:
                            sub["next"] = int(model / BLOCK)  # prochain bloc à envoyer
                            subs[cls] = sub
                            reply(cls, sub, model, [encode_wave(w) for w in WAVES])
                        elif cls == CLASS_NUM:
                            sub["next"] = now + NUMERIC_CYCLE  # prochain envoi
                            subs[cls] = sub
                            reply(cls, sub, model, [encode_numeric(n, model, full=True) for n in NUMERICS])
                        else:  # alarmes... : non gérées
                            send(wire.remote_operation_error(req.invoke_id), client)

            # Pas de client : on s'annonce chaque seconde.
            if client is None and now - last_announce >= 1.0:
                last_announce = now
                send(wire.connect_indication("127.0.0.1", DATA_PORT), ANNOUNCE)

            # Client abonné : on envoie ce qui est arrivé à échéance.
            for cls, sub in list(subs.items()):
                if now >= sub["expires"]:
                    del subs[cls]
                elif cls == CLASS_WAVE:
                    done = int(model / BLOCK)  # blocs de 256 ms terminés
                    while sub["next"] < done:
                        listed = [w for w in WAVES if w["label"] in priority]
                        if listed:
                            reply(cls, sub, sub["next"] * BLOCK, [encode_wave(w, sub["next"]) for w in listed])
                        sub["next"] += 1
                elif now >= sub["next"]:
                    sub["next"] = max(sub["next"] + NUMERIC_CYCLE, now)
                    reply(cls, sub, model, [encode_numeric(n, model) for n in NUMERICS])
    except KeyboardInterrupt:
        print("arrêt")


if __name__ == "__main__":
    main()
