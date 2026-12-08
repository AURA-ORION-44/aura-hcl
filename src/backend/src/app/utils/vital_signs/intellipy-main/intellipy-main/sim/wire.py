"""Encodage binaire des messages *du moniteur* (le repo ne sait que les lire).

C'est de la plomberie du protocole IntelliVue : normalement, il n'y a pas
besoin d'y toucher. Les codes (OID, SCADA...) viennent des tables du codec
d'intellipy, donc client et serveur ne peuvent pas diverger.
"""

import math
import struct
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from intellipy.IntellivueDataFiles.IntellivueData import IntellivueData  # noqa: E402

TICKS_PER_SECOND = 8000  # le protocole compte le temps en 1/8000 s
_codec = IntellivueData()  # utilisé uniquement pour ses tables de codes

ATTR_POLL_PROFILE_SUPPORT = b"\x00\x01"
ATTR_POLL_PROFILE_EXT = b"\xf0\x01"
ATTR_RTSA_PRIO_LIST = b"\xf2\x3a"
EVT_MDS_CONN_INDIC = b"\x0d\x17"


def oid(name):
    return _codec.DataKeys["OIDType"][name]


def scada(name):
    return _codec.DataKeys["SCADAType"][name]


def key(table, name):
    return _codec.DataKeys[table][name]


# -- types de base -----------------------------------------------------------

def u16(x):
    return struct.pack(">H", x)


def u32(x):
    return struct.pack(">I", x)


def float_type(value):
    """FLOAT-Type Philips : 1 octet d'exposant + mantisse signée sur 24 bits."""
    for exponent in (-3, -2, -1, 0):
        mantissa = round(value * 10 ** (-exponent))
        if abs(mantissa) < 0x7FFFF0:
            break
    return struct.pack(">b", exponent) + struct.pack(">i", mantissa)[1:]


def string(text):
    encoded = text.encode("utf-16-be") + b"\x00\x00"
    return u16(len(encoded)) + encoded


def abs_time(moment):
    bcd = lambda n: ((n // 10) << 4) | (n % 10)  # noqa: E731
    return bytes(bcd(n) for n in (moment.year // 100, moment.year % 100, moment.month, moment.day,
                                  moment.hour, moment.minute, moment.second, moment.microsecond // 10000))


def ava(attribute_oid, value):
    return attribute_oid + u16(len(value)) + value


def attribute_list(avas):
    body = b"".join(avas)
    return u16(len(avas)) + u16(len(body)) + body


def type_id(class_name):
    return key("NomPartition", "NOM_PART_OBJ") + oid(class_name)


MDS = oid("NOM_MOC_VMS_MDS") + u16(0) + u16(0)
SPPDU = b"\xe1\x00\x00\x02"

# -- établissement de la connexion --------------------------------------------

def connect_indication(ip, data_port):
    """L'annonce que le moniteur diffuse (UDP 24005) tant que personne ne s'associe."""
    mac = b"\x00\x09\xfb\x00\x00\x01"
    net_info = mac + bytes(int(p) for p in ip.split(".")) + bytes((255, 255, 255, 0))
    proto = lambda appl, port: (key("ApplProtoID", appl) + key("TransProtoID", "TP_ID_UDP")  # noqa: E731
                                + u16(port) + u16(0))
    entries = [proto("AP_ID_ACSE", 24005)] * 3 + [proto("AP_ID_DATA_OUT", data_port)]
    protocols = u16(len(entries)) + u16(len(entries) * 8) + b"".join(entries)
    attributes = attribute_list([ava(oid("NOM_ATTR_NET_ADDR_INFO"), net_info),
                                 ava(oid("NOM_ATTR_PCOL_SUPPORT"), protocols)])
    event = MDS + u32(0) + EVT_MDS_CONN_INDIC + u16(len(attributes))
    roiv = u16(0) + key("CMDType", "CMD_EVENT_REPORT") + u16(len(event) + len(attributes))
    body = roiv + event + attributes
    return b"\x00\x00\x01\x00" + key("ro_type", "ROIV_APDU") + u16(len(body)) + body


def parse_poll_profile_ext(association_request):
    at = association_request.find(ATTR_POLL_PROFILE_EXT + b"\x00\x08")
    return 0 if at < 0 else struct.unpack(">I", association_request[at + 4: at + 8])[0]


def _asn_length(n):
    return bytes([n]) if n < 128 else b"\x81" + bytes([n]) if n < 256 else b"\x82" + u16(n)


def association_response(granted_ext_options, min_poll_period_s=60.0):
    ext = u32(granted_ext_options) + u16(0) + u16(0)
    profile = (key("PollProfileRevision", "POLL_PROFILE_REV_0")
               + u32(round(min_poll_period_s * TICKS_PER_SECOND))
               + u32(1400) + u32(1400) + u32(0xFFFFFFFF)
               + key("PollProfileOptions", "P_OPT_DYN_CREATE_AND_DELETE")
               + attribute_list([ava(ATTR_POLL_PROFILE_EXT, ext)]))
    user_info = (key("ProtocolVersion", "MDDL_VERSION1") + key("NomenclatureVersion", "NOMEN_VERSION")
                 + key("FunctionalUnits", "None") + key("SystemType", "SYST_SERVER")
                 + key("StartupMode", "HOT_START") + u16(0) + u16(0)
                 + attribute_list([ava(ATTR_POLL_PROFILE_SUPPORT, profile)]))
    marker = b"\xbe\x80\x28\x80\x02\x01\x02\x81"
    presentation = (b"\x61\x80\x30\x80\x02\x01\x01\xa0\x80\x61\x80\x30\x80\x02\x01\x01\xa0\x80"
                    + marker + _asn_length(len(user_info)) + user_info + b"\x00" * 16)
    return b"\x0e\x00" + b"\xc1" + bytes([min(len(presentation), 255)]) + presentation


def mds_create_event(relative_ticks, wall_clock):
    """Donne au client l'origine des horloges du moniteur."""
    attributes = attribute_list([
        ava(oid("NOM_ATTR_ID_MODEL"), u16(10) + b"intellipy\x00" + u16(10) + b"simulator\x00"),
        ava(oid("NOM_ATTR_ID_BED_LABEL"), string("SIM")),
        ava(oid("NOM_ATTR_TIME_ABS"), abs_time(wall_clock)),
        ava(oid("NOM_ATTR_TIME_REL"), u32(relative_ticks)),
    ])
    info = MDS + attributes
    event = MDS + u32(relative_ticks) + oid("NOM_NOTI_MDS_CREAT") + u16(len(info))
    roiv = u16(1) + key("CMDType", "CMD_CONFIRMED_EVENT_REPORT") + u16(len(event) + len(info))
    body = roiv + event + info
    return SPPDU + key("ro_type", "ROIV_APDU") + u16(len(body)) + body


def release_response():
    return bytes.fromhex("0a18c11661803080020101a08062808001000000000000000000")


# -- réponses aux requêtes --------------------------------------------------

def remote_operation_error(invoke_id):
    """Poll refusé (tout ce qui n'est pas une courbe)."""
    inner = u16(invoke_id) + u16(2) + u16(0)
    return SPPDU + key("ro_type", "ROER_APDU") + u16(len(inner)) + inner


def observation(handle, avas):
    return u16(handle) + attribute_list(avas)


def poll_reply(invoke_id, poll_number, sequence_no, relative_ticks, wall_clock, object_class, observations):
    """Une réponse de poll étendu contenant des objets (ici : des courbes)."""
    poll_info = b"".join(observations)
    context = u16(1) + u16(len(observations)) + u16(len(poll_info)) + poll_info
    body = (u16(poll_number) + u16(sequence_no) + u32(relative_ticks & 0xFFFFFFFF) + abs_time(wall_clock)
            + type_id(object_class) + oid("ALL") + u16(1) + u16(len(context)) + context)
    result = MDS + oid("NOM_ACT_POLL_MDIB_DATA_EXT") + u16(len(body)) + body
    inner = u16(invoke_id) + key("CMDType", "CMD_CONFIRMED_ACTION") + u16(len(result)) + result
    return SPPDU + key("ro_type", "RORS_APDU") + u16(len(inner)) + inner


def parse_priority_list(request):
    """Codes des courbes demandées par le client (SetPriorityList)."""
    count = struct.unpack(">H", request[34:36])[0]
    return [request[38 + 4 * i: 42 + 4 * i] for i in range(count)]


def set_priority_reply(invoke_id, codes):
    labels = u16(len(codes)) + u16(4 * len(codes)) + b"".join(codes)
    result = MDS + attribute_list([ava(ATTR_RTSA_PRIO_LIST, labels)])
    inner = u16(invoke_id) + key("CMDType", "CMD_CONFIRMED_SET") + u16(len(result)) + result
    return SPPDU + key("ro_type", "RORS_APDU") + u16(len(inner)) + inner


class Request:
    """Une requête du client, réduite à ce dont le serveur a besoin."""

    def __init__(self, data):
        self.raw = data
        self.kind = "unknown"  # association_request, release_request, abort, extended_poll, set_priority_list...
        self.invoke_id = 0
        self.poll_number = 0
        self.object_class = None
        self.duration_ticks = None

        first = data[:1]
        if first == b"\x0d":
            self.kind = "association_request"
        elif first == b"\x09":
            self.kind = "release_request"
        elif first == b"\x19":
            self.kind = "abort"
        elif first == b"\xe1" and len(data) >= 14:
            ro_type, command = data[4:6], data[10:12]
            self.invoke_id = struct.unpack(">H", data[8:10])[0]
            if ro_type == b"\x00\x01" and command == b"\x00\x07":
                self.poll_number = struct.unpack(">H", data[28:30])[0]
                self.object_class = data[32:34]
                if data[24:26] == oid("NOM_ACT_POLL_MDIB_DATA_EXT"):
                    self.kind = "extended_poll"
                    self.duration_ticks = struct.unpack(">I", data[44:48])[0]
            elif ro_type == b"\x00\x01" and command == b"\x00\x05":
                self.kind = "set_priority_list"
