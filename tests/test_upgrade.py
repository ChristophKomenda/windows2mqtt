from windows2mqtt import providers as p
from windows2mqtt.agent import discovery
from types import SimpleNamespace

def test_binary_discovery():
    s = p.Sensor('battery_ac_binary','AC power connected','ON',device_class='plug',component='binary_sensor')
    d = discovery(s, {'identifiers':['test']}, 'base',60)
    assert d['payload_on']=='ON' and d['payload_off']=='OFF'
    assert 'state_class' not in d

def test_gpu_battery_skip(monkeypatch):
    monkeypatch.setattr(p.psutil,'sensors_battery',lambda: SimpleNamespace(power_plugged=False))
    monkeypatch.setitem(p.PROVIDERS,'nvidia',lambda: [p.Sensor('x','X',1)])
    assert list(p.collect(['nvidia'],skip_gpu_on_battery=True))==[]
    assert len(list(p.collect(['nvidia'])))==1

def test_generic_graphics(monkeypatch):
    monkeypatch.setattr(p,'rows',lambda _: [{'PNPDeviceID':'abc','Name':'AMD','DriverVersion':'1'}])
    assert len(list(p.graphics()))==2

def test_precision():
    assert p.Sensor('fan','Fan',20,'rpm').metadata()['suggested_display_precision']==0

def test_network(monkeypatch):
    monkeypatch.setattr(p.psutil,'net_if_stats',lambda: {'LAN':SimpleNamespace(isup=True,speed=1000)})
    assert [s.value for s in p.network()]==['ON',1000]

def test_legacy_config_migration():
    from windows2mqtt.agent import configured_providers, LEGACY_PROVIDERS, NEW_PROVIDERS
    assert configured_providers({'providers': LEGACY_PROVIDERS}) == LEGACY_PROVIDERS + NEW_PROVIDERS
    assert configured_providers({'providers': ['system']}) == ['system']
    assert configured_providers({'providers': LEGACY_PROVIDERS, 'provider_config_version': 2}) == LEGACY_PROVIDERS
    assert configured_providers({'providers': []}) == []

def test_virtual_network_filter(monkeypatch):
    monkeypatch.setattr(p.psutil, 'net_if_stats', lambda: {n: SimpleNamespace(isup=True, speed=100) for n in ['WLAN', 'Loopback Pseudo-Interface 1', 'LAN-Verbindung* 9', 'vEthernet (Default)']})
    assert len(list(p.network())) == 2
    assert len(list(p.network(include_virtual=True))) == 8

def test_binary_expiry_metadata():
    s = p.Sensor('x','X','ON',component='binary_sensor')
    assert 'expire_after' not in discovery(s, {'identifiers':['test']}, 'base',60)

def test_mutex_error(monkeypatch):
    from windows2mqtt import singleton as m
    import pytest
    class Fn:
        def __init__(self, value): self.value = value
        def __call__(self, *args): return self.value
    monkeypatch.setattr(m.ctypes, 'WinDLL', lambda *a, **k: SimpleNamespace(CreateMutexW=Fn(None), CloseHandle=Fn(True)), raising=False)
    monkeypatch.setattr(m.ctypes, 'set_last_error', lambda _: None, raising=False)
    monkeypatch.setattr(m.ctypes, 'get_last_error', lambda: 5, raising=False)
    with pytest.raises(m.InstanceUnavailable, match='access denied'):
        with m.single_instance('test1234'):
            pytest.fail('must not proceed')
