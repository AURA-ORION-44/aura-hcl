"""The simulated monitor against the real client.

The decisive test is the end-to-end one: an unmodified ``IntellivueClient``
associates with ``MonitorSimulator`` over loopback UDP, enumerates it, subscribes
to waveforms and streams. The encoder tests decode everything with the same codec
the client uses, so a regression in ``simulator/wire.py`` fails here first.
"""

import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "simulator"))

import wire  # noqa: E402
from monitor_sim import MonitorSimulator  # noqa: E402
from signals import NUMERICS, WAVES, Patient  # noqa: E402

from intellipy.client import IntellivueClient  # noqa: E402
from intellipy.IntellivueDataFiles.IntellivueData import IntellivueData  # noqa: E402

# Non-default ports, so the tests cannot collide with a simulator left running.
DATA_PORT = 24305
ANNOUNCE_PORT = 24205


@pytest.fixture(scope="module")
def codec():
    return IntellivueData()


@pytest.fixture()
def simulator():
    sim = MonitorSimulator(data_port=DATA_PORT, announce_port=ANNOUNCE_PORT, scenario="normal").start()
    yield sim
    sim.stop()


def make_client():
    return IntellivueClient("udp", portNumber=ANNOUNCE_PORT, timeout=2.0)


# -- encoders ----------------------------------------------------------------


def test_connect_indication_tells_the_client_where_to_go(codec):
    message = wire.connect_indication("10.1.2.3", 24105)
    assert codec.getMessageType(message) == "ConnectIndicationEvent"
    _, port, address = codec.readData(message)
    assert (port, address) == (24105, "10.1.2.3")


def test_association_response_carries_the_negotiated_poll_profile(codec):
    message = wire.association_response(0x8B000000, min_poll_period_s=20)
    assert codec.getMessageType(message) == "AssociationResponse"
    info = codec.readData(message)["AssocRespUserData"]["MDSEUserInfoStd"]
    assert info["SystemType"] == "SYST_SERVER"
    profile = info["supported_aprofiles"]["AttributeList"]["AVAType"]["NOM_POLL_PROFILE_SUPPORT"][
        "AttributeValue"]["PollProfileSupport"]
    assert profile["min_poll_period"]["RelativeTime"] == 20 * wire.TICKS_PER_SECOND


def test_create_event_carries_the_clocks(codec):
    message = wire.mds_create_event(123456, datetime(2026, 11, 24, 8, 30, 15))
    assert codec.getMessageType(message) == "MDSCreateEvent"
    decoded, reply_parameters = codec.readData(message)
    attributes = decoded["MDSCreateInfo"]["MDSAttributeList"]["AttributeList"]["AVAType"]
    assert attributes["NOM_ATTR_TIME_REL"]["AttributeValue"]["RelativeTime"] == 123456
    time_abs = attributes["NOM_ATTR_TIME_ABS"]["AttributeValue"]["AbsoluteTime"]
    assert (time_abs["year"], time_abs["month"], time_abs["day"]) == (26, 11, 24)
    assert reply_parameters["invoke_id"] == 1  # what the client echoes back


@pytest.mark.parametrize("value", [0, 72, -1.5, 36.8, 120.25, 3872])
def test_float_type_round_trips(codec, value):
    encoded = wire.float_type(value)
    decoded = {}
    codec.readFLOAT(0, decoded, encoded)
    assert decoded["FLOATType"] == pytest.approx(value, abs=1e-3)


def test_float_type_nan(codec):
    decoded = {}
    codec.readFLOAT(0, decoded, wire.float_type(None))
    assert decoded["FLOATType"] == "Not a number"


def test_error_reply_is_classified_as_such(codec):
    assert codec.getMessageType(wire.remote_operation_error(1)) == "RemoteOperationError"


def test_linked_and_final_poll_replies_are_classified(codec):
    obs = wire.observation(5, [wire.ava(wire.oid("NOM_ATTR_ID_HANDLE"), wire.u16(5))])
    now = datetime.now()
    linked = wire.poll_reply(1, 1, 1, 0, now, "NOM_MOC_VMO_METRIC_NU", {1: [obs]}, linked=(1, 1))
    final = wire.poll_reply(1, 1, 2, 0, now, "NOM_MOC_VMO_METRIC_NU", {1: [obs]})
    assert codec.getMessageType(linked) == "LinkedMDSExtendedPollActionResult"
    assert codec.getMessageType(final) == "MDSExtendedPollActionResult"
    assert codec.readData(final)["PollMdibDataReplyExt"]["sequence_no"] == 2


def test_client_requests_are_understood(codec):
    poll = wire.Request(bytes(codec.writeData("MDSExtendedPollActionWAVE", {"RelativeTime": 80000, "poll_number": 2})))
    assert (poll.kind, poll.poll_number, poll.duration_ticks) == ("extended_poll", 2, 80000)
    assert codec.DataKeys["OIDType"][poll.object_class] == "NOM_MOC_VMO_METRIC_SA_RT"

    labels = [b"\x00\x02\x4b\xb4", b"\x00\x02\x01\x02"]
    request = bytes(codec.writeData("MDSSetPriorityListWAVE", {"TextIdLabel": labels}))
    assert wire.Request(request).kind == "set_priority_list"
    assert wire.parse_priority_list(request) == (wire.ATTR_RTSA_PRIO_LIST, labels)


# -- physiology ----------------------------------------------------------------


def test_ecg_beat_rate_matches_the_vital_sign():
    patient = Patient("normal", seed=3)
    fs = 250
    t = np.arange(0, 30, 1 / fs)
    lead = patient.ecg(t)["NOM_ECG_ELEC_POTL_II"]
    peaks = np.flatnonzero((lead[1:-1] > 0.6) & (lead[1:-1] >= lead[:-2]) & (lead[1:-1] > lead[2:])) + 1
    rate = 60 / np.diff(t[peaks]).mean()
    assert rate == pytest.approx(patient.vitals(25)["hr"], rel=0.08)


def test_hypoxia_scenario_desaturates_and_alarms():
    patient = Patient("hypoxia", seed=1)
    low = patient.vitals(50)
    assert low["spo2"] < 90
    assert any(a["text"] == "SpO2 LOW" for a in patient.alarms(low))
    assert not patient.alarms(patient.vitals(10))


def test_blocks_join_without_gaps():
    """Consecutive blocks drawn by index must continue the same waveform."""
    patient = Patient("normal", seed=5)
    spec = WAVES[1]
    t = (np.arange(8 * spec.samples_per_block)) / spec.sampling_rate
    whole = patient.pleth(t)
    seam = spec.samples_per_block
    assert abs(whole[seam] - whole[seam - 1]) < 0.05


# -- end to end ----------------------------------------------------------------


def test_real_client_associates_enumerates_and_streams(simulator):
    with make_client() as client:
        assert client.associate()
        assert client.keep_alive_time == simulator.keep_alive

        signals = client.enumerate()
        kinds = Counter(s.kind for s in signals)
        assert kinds["wave"] == len(WAVES)
        assert kinds["numeric"] == len(NUMERICS)
        assert kinds["alarm"] == 1

        waves = [s for s in signals if s.kind == "wave"]
        assert client.set_wave_priority(waves) is not None
        assert client.get_priority_list() is not None

        samples = list(client.stream(duration=4))

    by_kind = Counter(s["kind"] for s in samples)
    assert by_kind["wave"] > 30 and by_kind["numeric"] > 20

    # numerics are plausible vital signs
    last = {}
    for s in samples:
        if s["kind"] == "numeric":
            last[s["label"]] = s["value"]
    assert 60 <= last["Heart Rate"] <= 90
    assert 94 <= last["Arterial Oxigen Saturation"] <= 100
    assert last["non-invasive blood pressure_SYS"] > last["non-invasive blood pressure_DIA"]

    # waveforms arrive with the rates and the number of samples the monitor announced
    blocks = defaultdict(list)
    for s in samples:
        if s["kind"] == "wave":
            blocks[s["label"]].append(s)
    assert {b[0]["sampling_rate"] for b in blocks.values()} == {250.0, 125.0, 62.5}
    for label, items in blocks.items():
        times = np.concatenate([b["time"] for b in items])
        steps = np.diff(times)
        assert np.all(steps > 0), f"{label}: time must increase"
        assert np.allclose(steps, steps[0], rtol=1e-6), f"{label}: samples must be evenly spaced"
    ecg = np.concatenate([b["wave"] for b in blocks["NOM_ECG_ELEC_POTL_II"]])
    assert 0.8 < ecg.max() < 1.4 and -0.5 < ecg.min() < 0  # mV, R wave about 1 mV


def test_no_waves_without_a_priority_list(simulator):
    """As on a real monitor: the priority list starts empty, so no waveform streams."""
    with make_client() as client:
        client.associate()
        client.enumerate()
        kinds = Counter(s["kind"] for s in client.stream(duration=2))
    assert kinds["wave"] == 0 and kinds["numeric"] > 0


def test_patient_demographics_are_fictional_and_decodable(simulator):
    with make_client() as client:
        client.associate()
        patient = client.get_patient_demographics()
    assert patient["state"] == "ADMITTED"
    assert patient["patient_id"] == "SIM-0001"
    assert patient["height"][0] == 180 and patient["weight"][0] == 75


def test_alarms_are_decoded_by_the_client(simulator):
    """Encode an alarm object by hand and let the client's own parser read it."""
    vitals = {"hr": 135, "spo2": 84, "pulse": 135, "rr": 15, "temp": 36.8, "perf": 3.0, "nbp": (120, 80, 93)}
    obs = simulator._alarm_object(vitals)
    message = wire.poll_reply(1, 3, 1, 0, datetime.now(), "NOM_MOC_VMO_AL_MON", {0: [obs]})
    client = make_client()
    alarms = [s for s in client._decode_poll_reply(IntellivueData().readData(message)) if s["kind"] == "alarm"]
    client.socket.close()
    assert {a["text"] for a in alarms} == {"SpO2 LOW", "HR HIGH"}
    assert all(a["alarm_type"].endswith("_P_AL") for a in alarms)


def test_client_can_reassociate_after_releasing(simulator):
    for _ in range(2):
        with make_client() as client:
            assert client.associate()
            assert any(s["kind"] == "numeric" for s in client.stream(duration=1.5))
    assert simulator.stats["associations"] == 2
