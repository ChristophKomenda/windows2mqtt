"""Read-only providers. Optional hardware must never prevent basic telemetry."""
import csv
import hashlib
import json
import logging
import math
import platform
import ctypes
from importlib.metadata import entry_points
import shutil
import subprocess
import time
from dataclasses import dataclass
import psutil

LOG = logging.getLogger(__name__)

@dataclass(frozen=True)
class Sensor:
    key: str
    name: str
    value: object
    unit: str | None = None
    device_class: str | None = None

    precision: int | None = None
    component: str = "sensor"

    def metadata(self):
        data = {"name": self.name}
        if self.unit:
            data.update(unit_of_measurement=self.unit, state_class="measurement")
        if self.precision is not None:
            data["suggested_display_precision"] = self.precision
        elif self.unit == "rpm" or self.name == "Charge cycles":
            data["suggested_display_precision"] = 0
        if self.component == "binary_sensor":
            data.update(payload_on="ON", payload_off="OFF")
        if self.device_class:
            data["device_class"] = self.device_class
        return data


def number(value):
    try:
        n = float(value)
        return n if math.isfinite(n) else None
    except (ValueError, TypeError):
        return None


def key_for(value):
    return hashlib.sha256(str(value).encode()).hexdigest()[:16]


def powershell(script):
    command = "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; [Console]::OutputEncoding=[Text.Encoding]::UTF8; " + script
    result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), capture_output=True, encoding="utf-8", errors="replace", timeout=25, check=True)
    return json.loads(result.stdout)


def rows(script):
    data = powershell("$r = @(" + script + "); ConvertTo-Json -InputObject $r -Depth 4 -Compress")
    return data if isinstance(data, list) else []


def system():
    mem = psutil.virtual_memory()
    yield Sensor("cpu_usage", "CPU usage", psutil.cpu_percent(), "%")
    yield Sensor("cpu_logical", "Logical CPUs", psutil.cpu_count())
    yield Sensor("memory_usage", "Memory usage", mem.percent, "%")
    yield Sensor("memory_available", "Available memory", round(mem.available / 2**30, 2), "GiB", "data_size")
    yield Sensor("memory_total", "Total memory", round(mem.total / 2**30, 2), "GiB", "data_size")
    yield Sensor("uptime", "Uptime", max(0, round(time.time()-psutil.boot_time())), "s", "duration")
    freq = psutil.cpu_freq()
    if freq and freq.current > 0:
        yield Sensor("cpu_frequency", "CPU frequency", round(freq.current), "MHz", "frequency")
    for disk in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(disk.mountpoint)
        except OSError:
            continue
        k = key_for(disk.mountpoint)
        yield Sensor(f"volume_{k}_usage", f"Volume {disk.mountpoint} usage", usage.percent, "%")
        yield Sensor(f"volume_{k}_free", f"Volume {disk.mountpoint} free", round(usage.free/2**30,2), "GiB", "data_size")
    battery = psutil.sensors_battery()
    if battery:
        yield Sensor("battery_level", "Battery level", battery.percent, "%", "battery")
        if battery.power_plugged is not None:
            yield Sensor("battery_ac", "AC power", "connected" if battery.power_plugged else "disconnected")
            yield Sensor("battery_ac_binary", "AC power connected", "ON" if battery.power_plugged else "OFF", device_class="plug", component="binary_sensor")


def hp():
    for r in rows("Get-CimInstance -Namespace root/HP/InstrumentedBIOS -ClassName HP_BIOSNumericSensor | Select-Object Name,InstanceName,CurrentReading,CurrentState,BaseUnits,UnitModifier,Active"):
        if not r.get("Active") or not r.get("InstanceName"):
            continue
        k = "hp_" + key_for(r["InstanceName"])
        v = number(r.get("CurrentReading"))
        exponent = number(r.get("UnitModifier"))
        if v is not None and exponent is not None and -12 <= exponent <= 12:
            v *= 10**exponent
            unit = {2:"°C", 19:"rpm"}.get(r.get("BaseUnits"))
            if unit and (unit != "°C" or -40 <= v <= 150) and (unit != "rpm" or v >= 0):
                yield Sensor(k, "HP " + r["Name"], v, unit, "temperature" if unit == "°C" else None)
        if r.get("CurrentState"):
            yield Sensor(k+"_status", "HP " + r["Name"]+" status", r["CurrentState"])


def acpi():
    for r in rows("Get-CimInstance -Namespace root/WMI -ClassName MSAcpi_ThermalZoneTemperature | Select-Object InstanceName,CurrentTemperature"):
        v = number(r.get("CurrentTemperature"))
        if v is None or not r.get("InstanceName"):
            continue
        c = round(v/10-273.15,1)
        # Near-zero firmware readings are suspicious; omit by default.
        if 1 <= c <= 150:
            yield Sensor("acpi_"+key_for(r["InstanceName"]), "ACPI "+r["InstanceName"].split('\\')[-1], c, "°C", "temperature")


def nvidia():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return
    fields = "uuid,name,temperature.gpu,utilization.gpu,memory.used,memory.total,power.draw,power.limit,fan.speed"
    result = subprocess.run([exe, "--query-gpu="+fields, "--format=csv,noheader,nounits"], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), capture_output=True, text=True, timeout=15, check=True)
    specs = [("temperature","Temperature","°C","temperature"),("usage","Usage","%",None),("memory_used","VRAM used","MiB","data_size"),("memory_total","VRAM total","MiB","data_size"),("power","Power","W","power"),("power_limit","Power limit","W","power"),("fan","Fan speed","%",None)]
    for row in csv.reader(result.stdout.splitlines(), skipinitialspace=True):
        if len(row)!=9 or not row[0].startswith("GPU-"):
            continue
        prefix = "nvidia_"+key_for(row[0])
        for (k,name,unit,dc), raw in zip(specs,row[2:]):
            v = number(raw)
            if v is not None:
                yield Sensor(prefix+"_"+k, row[1]+" "+name,v,unit,dc)


def storage():
    for r in rows("Get-PhysicalDisk | ForEach-Object { $d=$_; $c=$null; try {$c=$d | Get-StorageReliabilityCounter -ErrorAction Stop} catch {}; [pscustomobject]@{Id=$d.UniqueId;Name=$d.FriendlyName;Health=[string]$d.HealthStatus;Temperature=$c.Temperature;Wear=$c.Wear;Hours=$c.PowerOnHours} }"):
        if not r.get("Id"):
            continue
        k = "disk_"+key_for(r["Id"])
        name = r.get("Name") or "Disk"
        if r.get("Health"):
            yield Sensor(k+"_health",name+" health",r["Health"])
        for prop,suffix,label,unit,dc in [("Temperature","temp","temperature","°C","temperature"),("Wear","wear","wear","%",None),("Hours","hours","power-on hours","h","duration")]:
            v = number(r.get(prop))
            if v is not None and (1 <= v <= 150 if prop=="Temperature" else v>=0):
                yield Sensor(k+"_"+suffix,name+" "+label,v,unit,dc)


def battery():
    specs = [("BatteryFullChargedCapacity","FullChargedCapacity","full_capacity","Full charge capacity","Wh"),("BatteryStaticData","DesignedCapacity","design_capacity","Design capacity","Wh"),("BatteryCycleCount","CycleCount","cycles","Charge cycles",None)]
    for cls, prop, key, label, unit in specs:
        try:
            data = rows(f"Get-CimInstance -Namespace root/WMI -ClassName {cls} | Select-Object InstanceName,{prop}")
        except (OSError, subprocess.SubprocessError, ValueError):
            continue
        for r in data:
            v = number(r.get(prop))
            if v is not None and 0 <= v < 4294967295 and (v>0 or not unit):
                yield Sensor("battery_"+key_for(r.get("InstanceName"))+"_"+key,label,round(v/1000,3) if unit else v,unit,"energy" if unit else None)

def is_admin():
    return platform.system() == "Windows" and bool(ctypes.windll.shell32.IsUserAnAdmin())


def diagnostics():
    yield Sensor("agent_elevated", "Agent elevated", "ON" if is_admin() else "OFF", component="binary_sensor")
    yield Sensor("os_version", "Windows version", platform.version())
    yield Sensor("boot_time", "Last boot", __import__("datetime").datetime.fromtimestamp(psutil.boot_time(), __import__("datetime").timezone.utc).isoformat(), device_class="timestamp")


def network(*, include_virtual=False):
    # Conservative name-based filter; OEM/localized names vary.

    for name, stats in psutil.net_if_stats().items():
        if not include_virtual and ("loopback" in name.casefold() or "*" in name or name.casefold().startswith("vethernet")):
            continue
        k = "net_" + key_for(name)
        yield Sensor(k+"_link", name+" link", "ON" if stats.isup else "OFF", device_class="connectivity", component="binary_sensor")
        if stats.speed > 0:
            yield Sensor(k+"_speed", name+" link speed", stats.speed, "Mbit/s", "data_rate")


def graphics():
    # Generic inventory, not a claim of AMD/Intel temperature support.
    for r in rows("Get-CimInstance Win32_VideoController | Select-Object PNPDeviceID,Name,DriverVersion"):
        if r.get("PNPDeviceID") and r.get("Name"):
            k = "gpu_" + key_for(r["PNPDeviceID"])
            yield Sensor(k+"_name", r["Name"]+" adapter", r["Name"])
            if r.get("DriverVersion"):
                yield Sensor(k+"_driver", r["Name"]+" driver", r["DriverVersion"])


PROVIDERS = {"system":system,"hp":hp,"acpi":acpi,"nvidia":nvidia,"storage":storage,"battery":battery,"diagnostics":diagnostics,"network":network,"graphics":graphics}


def load_plugins():
    # Explicit opt-in via installed packages and provider name in config.
    for ep in entry_points(group="windows2mqtt.providers"):
        if ep.name not in PROVIDERS:
            try:
                provider = ep.load()
                if callable(provider):
                    PROVIDERS[ep.name] = provider
            except Exception as exc:
                LOG.warning("Plugin %s unavailable: %s", ep.name, type(exc).__name__)


def collect(enabled, *, skip_gpu_on_battery=False, include_virtual_network=False):
    for name in enabled:
        try:
            if name == "nvidia" and skip_gpu_on_battery:
                battery_info = psutil.sensors_battery()
                if battery_info and battery_info.power_plugged is False:
                    LOG.info("Provider %s skipped on battery", name)
                    continue
            readings = list(network(include_virtual=True) if name == "network" and include_virtual_network else PROVIDERS[name]())
            LOG.info("Provider %s: %d readings", name, len(readings))
            yield from readings
        except Exception as exc:
            if isinstance(exc, subprocess.CalledProcessError) and "0x80041003" in (exc.stderr or ""):
                LOG.warning("Provider %s requires additional Windows permissions (0x80041003)", name)
            else:
                LOG.warning("Provider %s unavailable: %s", name, type(exc).__name__)
