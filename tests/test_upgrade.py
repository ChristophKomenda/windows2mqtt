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
