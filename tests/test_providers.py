from windows2mqtt import providers as p


def test_number():
    assert p.number('0') == 0
    assert p.number('N/A') is None
    assert p.number('NaN') is None
    assert p.number(None) is None


def test_hp(monkeypatch):
    monkeypatch.setattr(p,'rows',lambda _: [dict(Active=True,InstanceName='a',Name='CPU',CurrentReading=45,UnitModifier=0,BaseUnits=2,CurrentState='Normal'),dict(Active=True,InstanceName='b',Name='Fan',CurrentReading=0,UnitModifier=0,BaseUnits=19)])
    values=list(p.hp())
    assert len(values)==3
    assert values[0].value==45
    assert values[2].value==0
    assert values[0].device_class=='temperature'


def test_acpi(monkeypatch):
    monkeypatch.setattr(p,'rows',lambda _: [dict(InstanceName='CPU',CurrentTemperature=3132),dict(InstanceName='PCH',CurrentTemperature=2732)])
    values=list(p.acpi())
    assert len(values)==1
    assert values[0].value==40.1


def test_provider_isolation(monkeypatch):
    def fail():
        raise OSError('unsupported')
    monkeypatch.setitem(p.PROVIDERS,'hp',fail)
    monkeypatch.setitem(p.PROVIDERS,'system',lambda: iter([p.Sensor('x','X',1)]))
    assert len(list(p.collect(['hp','system'])))==1


def test_discovery():
    from windows2mqtt.agent import discovery
    d=discovery(p.Sensor('temp','Temperature',45,'°C','temperature'),{'identifiers':['test']},'base',60)
    assert d['unique_id']=='test_temp'
    assert d['state_topic']=='base/state/temp'
    assert d['availability_topic']=='base/availability'
    assert d['device_class']=='temperature'


def test_storage_missing_values(monkeypatch):
    monkeypatch.setattr(p,'rows',lambda _: [dict(Id='disk',Name='SSD',Health='Healthy',Temperature=33,Wear=0,Hours=None)])
    values=list(p.storage())
    assert len(values)==3
    assert values[-1].value==0
