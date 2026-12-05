"""MQTT discovery, availability and local configuration."""
import argparse
import math
import getpass
import json
import logging
from pathlib import Path
import platform
import re
import signal
import socket
import threading
import time
import uuid
from . import __version__
from .providers import collect, PROVIDERS, powershell, is_admin, load_plugins
from .intelligence import augment_readings
from .adaptive import AdaptiveObserver
from .intelligence import evaluate
from . import history

LOG = logging.getLogger(__name__)


def discovery(sensor, device, base, interval):
    return {**sensor.metadata(), "unique_id": device["identifiers"][0]+"_"+sensor.key,
            "state_topic": base+"/state/"+sensor.key, "availability_topic": base+"/availability",
            "device": device, **({"expire_after": max(180, interval*4+120)} if sensor.component == "sensor" else {})}


LEGACY_PROVIDERS = ["system", "hp", "acpi", "nvidia", "storage", "battery"]
NEW_PROVIDERS = ["diagnostics", "network", "graphics"]


def state_payload(sensor):
    """Serialize known observations and explicit unknowns."""
    value = sensor.value

    if value is None:
        return "None"

    if sensor.unit is not None:
        if type(value) not in (int, float):
            return "None"

        try:
            if not math.isfinite(value):
                return "None"
        except OverflowError:
            return "None"

    return str(value)


def configured_providers(config):
    """Migrate the exact legacy default, preserving custom selections."""
    enabled = config.get("providers", LEGACY_PROVIDERS + NEW_PROVIDERS)
    if not isinstance(enabled, list) or any(not isinstance(x, str) or x not in PROVIDERS for x in enabled):
        raise ValueError("Unknown provider")
    if config.get("provider_config_version", 1) == 1 and enabled == LEGACY_PROVIDERS:
        return enabled + NEW_PROVIDERS
    return list(dict.fromkeys(enabled))


def main():
    load_plugins()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.local.json")
    parser.add_argument("--probe", action="store_true", help="Print local readings without MQTT")
    parser.add_argument("--configure", action="store_true", help="Create local configuration interactively")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if platform.system() != "Windows":
        parser.error("The agent runs on Windows; provider unit tests can run elsewhere.")
    path = Path(args.config).resolve()
    if args.configure:
        if path.exists():
            parser.error("Config already exists; edit it locally instead.")
        config = {"host": input("MQTT broker [192.168.178.50]: ").strip() or "192.168.178.50",
                  "port":1883,"username":input("MQTT username (blank if anonymous): ").strip(),
                  "password":getpass.getpass("MQTT password (stored locally in config): "),
                  "name":input("Device name ["+socket.gethostname()+"]: ").strip() or socket.gethostname(),
                  "device_id":uuid.uuid4().hex,"interval":60,"providers":LEGACY_PROVIDERS + NEW_PROVIDERS,"provider_config_version":2,"tls":False}
        with path.open("x",encoding="utf-8") as f:
            json.dump(config,f,indent=2)
        print("Saved",path)
        return
    if args.probe:
        for s in collect(PROVIDERS):
            print(f"{s.name}: {s.value} {s.unit or ''}")
        return
    config = json.loads(path.read_text(encoding="utf-8-sig"))
    ident = config["device_id"]
    if not re.fullmatch(r"[a-zA-Z0-9_-]{8,64}",ident):
        parser.error("Invalid device_id")
    interval = int(config.get("interval",60))
    if not 15 <= interval <= 86400:
        parser.error(
            "interval must be between 15 and 86400 seconds"
        )
    if type(config.get("endpoint_intelligence", False)) is not bool:
        parser.error("endpoint_intelligence must be a boolean")

    if type(config.get("endpoint_history", False)) is not bool:
        parser.error("endpoint_history must be a boolean")

    if config.get("endpoint_history", False) and not config.get(
        "endpoint_intelligence", False
    ):
        parser.error("endpoint_history requires endpoint_intelligence")

    try:
        enabled = configured_providers(config)
    except ValueError as exc:
        parser.error(str(exc))
    from .singleton import single_instance, InstanceUnavailable
    try:
        with single_instance(ident):
            from logging.handlers import RotatingFileHandler
            handler = RotatingFileHandler(path.parent / "windows2mqtt.log", maxBytes=1_000_000, backupCount=2, encoding="utf-8")
            handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
            logging.getLogger().addHandler(handler)
            try:
                LOG.info("Administrator: %s; active providers: %s", is_admin(), ", ".join(enabled))
                run(
                    config, ident, interval, enabled,
                    history_path=path.parent / (
                        "windows2mqtt-history-" + ident + ".sqlite3"
                    ),
                )
            finally:
                logging.getLogger().removeHandler(handler)
                handler.close()
    except InstanceUnavailable as exc:
        LOG.error("%s", exc)
        raise SystemExit(1) from None


def run(
    config, ident, interval, enabled, *, history_path=None
):
    base = "windows2mqtt/"+ident
    device = {"identifiers":["windows2mqtt_"+ident],"name":config.get("name",socket.gethostname()),"manufacturer":"Windows2MQTT","model":"Windows PC","sw_version":__version__}
    try:
        hardware = powershell("Get-CimInstance Win32_ComputerSystem | Select-Object Manufacturer,Model | ConvertTo-Json -Compress")
        device.update(manufacturer=hardware["Manufacturer"],model=hardware["Model"])
    except Exception:
        pass
    import paho.mqtt.client as mqtt
    stop = threading.Event()
    connected = threading.Event()
    connection_epoch = threading.Event()
    connection_epoch.set()
    refresh = threading.Event()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id="w2m-"+ident,protocol=mqtt.MQTTv311)
    if config.get("username"):
        client.username_pw_set(config["username"],config.get("password"))
    if config.get("tls"):
        client.tls_set(ca_certs=config.get("ca_file"))
    client.will_set(base+"/availability","offline",qos=1,retain=True)
    def on_connect(c,u,flags,reason,properties):
        if reason.is_failure:
            LOG.error("MQTT connection refused: %s",reason)
            return
        connection_epoch.set()
        connected.set()
        refresh.set()
        c.subscribe("homeassistant/status",qos=1)
        LOG.info("MQTT connected")
    def on_disconnect(c,u,flags,reason,properties):
        connected.clear()
        connection_epoch.set()
        LOG.info("MQTT disconnected: %s", reason)
    def on_message(c,u,msg):
        if msg.payload == b"online":
            refresh.set()
    client.on_connect=on_connect
    client.on_disconnect=on_disconnect
    client.on_message=on_message
    client.reconnect_delay_set(1,60)
    def publish(topic,payload,retain=False):
        info=client.publish(topic,payload,qos=1,retain=retain)
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            raise RuntimeError("MQTT publish failed")
        info.wait_for_publish(timeout=5)
        if not info.is_published():
            raise RuntimeError("MQTT acknowledgement timeout")
    signal.signal(signal.SIGINT,lambda *_:stop.set())
    signal.signal(signal.SIGTERM,lambda *_:stop.set())
    client.connect_async(config["host"],int(config.get("port",1883)),keepalive=30)
    client.loop_start()
    known={}
    adaptive = AdaptiveObserver(interval)
    history_session = uuid.uuid4().hex

    try:
        while not stop.is_set():
            if not connected.wait(1):
                adaptive.reset()
                history_session = uuid.uuid4().hex
                continue
            if connection_epoch.is_set():
                adaptive.reset()
                history_session = uuid.uuid4().hex
                known.clear()
                connection_epoch.clear()

            if refresh.is_set():
                known.clear()
                refresh.clear()
            collection_started = time.monotonic()
            readings={s.key:s for s in collect(enabled, skip_gpu_on_battery=config.get("skip_gpu_on_battery",False), include_virtual_network=config.get("include_virtual_network",False)) if s.value is not None}
            collection_ms = (
                time.monotonic() - collection_started
            ) * 1000

            if (
                connection_epoch.is_set()
                or not connected.is_set()
            ):
                adaptive.reset()
                history_session = uuid.uuid4().hex
                continue

            if config.get("endpoint_intelligence", False):
                raw_health = evaluate(readings)["health"]

                prior_at = adaptive.last_at

                for sensor in adaptive.sensors(
                    readings, time.monotonic()
                ):
                    if sensor.key not in readings:
                        # Explicit unknown states must
                        # replace obsolete measurements.
                        if sensor.value is None:
                            from dataclasses import replace
                            sensor = replace(
                                sensor, value="unknown"
                            )
                        readings[sensor.key] = sensor

                if prior_at is not None and (
                    len(adaptive.samples) <= 1
                ):
                    history_session = uuid.uuid4().hex

                historical = history.defaults()

                if config.get("endpoint_history", False):
                    if history_path is not None:
                        historical = history.record(
                            history_path,
                            ident,
                            history_session,
                            raw_health,
                            time.time(),
                            collection_ms,
                            max_gap=max(
                                300, min(interval * 3, 259200)
                            ),
                        )
                    else:
                        historical = history.defaults(
                            "unavailable"
                        )

                for sensor in history.sensors(historical):
                    if sensor.key not in readings:
                        if sensor.value is None:
                            from dataclasses import replace
                            sensor = replace(
                                sensor, value="unknown"
                            )
                        readings[sensor.key] = sensor

            readings = augment_readings(
                readings,
                config.get("endpoint_intelligence", False),
            )
            if stop.is_set():
                break
            if connected.is_set():
                try:
                    for key,s in readings.items():
                        topic=f"homeassistant/{s.component}/windows2mqtt_{ident}/{key}/config"
                        payload=json.dumps(discovery(s,device,base,interval),ensure_ascii=False)
                        if known.get(key)!=payload:
                            publish(topic,payload,True)
                            known[key]=payload
                        publish(base+"/state/"+key,state_payload(s))
                    publish(base+"/availability","online",True)
                    LOG.info("Published %d sensors",len(readings))

                    # Additive companion protocol. Legacy discovery,
                    # sensor topics and device identities stay unchanged.
                    if interval <= 86400:
                        try:
                            heartbeat = {
                                "protocol": 1,
                                "device_id": ident,
                                "agent_version": __version__,
                                "sensor_count": len(readings),
                                "interval": interval,
                            }
                            publish(
                                base+"/companion/heartbeat",
                                json.dumps(heartbeat),
                                False,
                            )
                        except (RuntimeError, ValueError):
                            LOG.warning("Companion heartbeat not published")

                except (RuntimeError,ValueError) as exc:
                    LOG.warning("Publish interrupted: %s",exc)
                    known.clear()
                    adaptive.reset()
                    history_session = uuid.uuid4().hex
            deadline=time.monotonic()+interval
            while not stop.is_set() and not refresh.is_set() and time.monotonic()<deadline:
                stop.wait(1)
    finally:
        if connected.is_set():
            try:
                publish(base+"/availability","offline",True)
            except Exception:
                pass
        client.disconnect()
        client.loop_stop()

if __name__ == "__main__":
    main()
