# LoRa and LoRaWAN configuration

## Scope and snapshot

This guide describes the inspected local FLoRA configuration on 6 December 2026. [config_snapshot/omnetpp.ini](config_snapshot/omnetpp.ini), [cloudDelays.xml](config_snapshot/cloudDelays.xml) and [energyConsumptionParameters.xml](config_snapshot/energyConsumptionParameters.xml) preserve the inputs. The simulator reads the WSL copies, not these documentation snapshots. Editing a snapshot does not change a run.

LoRa is the radio modulation layer. LoRaWAN adds network behavior such as device activation, addressing, MAC commands and application/network security. FLoRA models selected behavior; the bridge does not implement a complete physical LoRaWAN stack. The normative protocol reference is [LoRa Alliance TS001](https://resources.lora-alliance.org/technical-specifications/ts001-1-0-4-lorawan-l2-1-0-4-specification).

## Current radio and topology settings

| Parameter | Current value or origin | Interpretation |
|---|---|---|
| Network | `flora.simulations.LoRaNetworkTest` | FLoRA topology |
| Nodes and gateways | 2 nodes, 1 gateway | Camera mapped to node 0; vibration to node 1 |
| Node coordinates | (300,350) and (310,350) m | Configured independently from Webots |
| Gateway coordinates | (200,200) m | Single simulated reception site |
| Carrier frequency | Initial 868 MHz from SimpleLoRaApp NED default | One initial carrier; not a complete regional channel plan |
| Spreading factor | Initial SF7 for both nodes | Starting setting, not necessarily permanent under ADR |
| Transmit power | Initial 14 dBm | Node 0 explicit; node 1 inherits application default |
| Bandwidth | Initial 125 kHz | Node 0 explicit; node 1 default |
| Coding-rate parameter | `initialLoRaCR=4` | Integer used as `(CR + 4)` in installed transmitter formula, corresponding to factor 8; do not label it 4/5 |
| Header flag | `initialUseHeader=true` default | Application/radio setting; airtime formula itself contains hardcoded header terms |
| Application payload | 36-byte chunk, hex side field | Independent of the transmitter's hardcoded airtime payload value |
| First poll | Node 0 at 10 s; node 1 at 15 s | Per-node patterns are placed before the wildcard assignment |
| Later polls | 10 s at initial SF7 | The stock application imposes SF-dependent minimum timing |
| Packet limit | 0 | Stock convention meaning continue sending/polling |
| Scheduler | `omnetpp::cRealTimeScheduler` | Wall-clock pacing |
| Repeats | 1 | One run rather than a statistical campaign |
| Time resolution | `-11` | OMNeT++ simulation-time resolution exponent |

Increasing SF changes symbol duration; changing bandwidth and coding rate changes radio timing/robustness in the model. Do not infer measured coverage or battery life from a single parameter value. Antennas, geometry, interference and receiver behavior also matter.

## Airtime limitation discovered in the installed source

`src/LoRaPhy/LoRaTransmitter.cc::createTransmission` sets `payloadBytes=20` for node transmissions and 15 for gateway transmissions. It does not derive that value from the actual 36-byte application chunk. It uses an 8-symbol preamble and explicit constants in its payload-symbol expression. The application chunk length and radio timing calculation therefore disagree for this bridge payload.

Earlier documentation said that all 36 bytes were accounted for in airtime; that claim was incorrect. Delivery testing remains useful, but payload-size scaling, exact airtime, duty cycle and energy conclusions require a transmitter correction and validation. The simulator C++ code must be updated and rebuilt to change this behavior. Before radio experiments, calculate the modeled frame length including the model's overhead, update the airtime calculation, and compare it with reference calculations for selected SF/BW/coding-rate/header settings.

## Propagation and reception

The installed `LoRaMedium.ned` defaults to `ConstantSpeedPropagation`, `LoRaAnalogModel`, `LoRaLogNormalShadowing` path loss and dimensional background noise. The configured shadowing sigma is 3.57; the NED background noise default is -96.616 dBm. The INI also requests energy detection at -110 dBm, a maximum transmission duration of 4 seconds and a 1000 by 1000 m constraint area with z=0.

These parameters describe the model, not measured field conditions. The inherited INI's `pathLossType`, medium-cache and neighbor-cache assignments produce unused-entry warnings in this version. The log-normal path-loss model is supplied by the NED default even when the legacy `pathLossType` assignment is unused. The neighbor-cache range line of 546 m is therefore not an established working radio range.

## ADR and timing caveats

The server enables ADR with method `avg`; its NED margin default is 15. Node 0 explicitly enables node ADR; node 1 retains `evaluateADRinNode=false` by default. ADR is therefore asymmetric in the current demo. Inspect recorded SF/TP changes before claiming a fixed radio configuration.

The inherited SimpleLoRaApp repeatedly samples `timeToNextPacket` until it exceeds an SF-dependent threshold: 7.808 s at SF7, increasing to 171.2128 s at SF12. The bridge's fixed 10-second next-poll setting satisfies SF7, but a higher SF can make that stock loop unable to complete. Do not change SF or enable an ADR experiment that can raise SF without adapting this scheduling logic. Similarly, the first-packet code rejects intervals at or below five seconds.

The server waits 1.2 simulated seconds to collect gateway copies before selecting a reception and processing the scheduled packet. The output bridge hooks into that processing point. It is downstream of radio/gateway reception, not a bypass.

## Simulated backhaul and real host ports

| Link | Setting | Where it exists |
|---|---|---|
| Gateway to simulated server | UDP destination port 1000; gateway local port 2000 | Inside OMNeT++/INET |
| Simulated server downlink path | Destination port 2000 | Inside OMNeT++/INET |
| InternetCloud XML | 10 ms delay, 1 Gbps, no configured random drop | Simulated network |
| Edge into FLoRA | Shared `in1` / `in2` directories | Windows drive mounted in WSL |
| FLoRA server output | Shared `out` directory | Windows drive mounted in WSL |
| Application MQTT | TCP 1883 | Real Windows processes |
| Flask dashboard | TCP 8000 | Real Windows process |
| Image HTTP | TCP 8091 | Real Windows adapter |

Opening host UDP port 1000 or 2000 does not connect to the internal simulated server. No Semtech packet-forwarder protocol is implemented by this filesystem bridge.

## Energy model

The example enables `LoRaEnergyConsumer` and an ideal energy storage module. Its XML contains 3.3 V supply, receive/busy current values of 9.7, idle current 0.0001, and power-indexed transmit current values from 24 to 44 over 2-14 dBm. These are model inputs; consult the consumer's units/implementation when exporting energy. They do not include measured camera inference, Jetson/laptop power, HTTP images or the cloud. The airtime limitation also affects interpretation of modeled radio energy.

## Changing configurations

Edit the actual WSL `simulations/omnetpp.ini` for run settings; edit source and rebuild for behavioral changes. OMNeT++ uses the first matching INI assignment, so specific per-node entries must precede broad wildcards. Re-run with fresh UUIDs and inspect unused-entry warnings and effective parameters after any change.

For a new scientific profile, make both nodes explicit, choose a region/channel plan, define ADR symmetry, fix SF-aware polling and airtime, record seeds/repeats and verify delivery/loss counters. Do not treat the current 868 MHz profile as an approved physical deployment configuration. See [Physical LoRaWAN mapping](10_PHYSICAL_LORAWAN_MAPPING.md).

## Corrected live integration timing

The effective per-node keys are `**.loRaNodes[0].app[0].timeToFirstPacket = 10s` and `**.loRaNodes[1].app[0].timeToFirstPacket = 15s`, before the general wildcard. Earlier `app` paths without `[0]` were unused and caused simultaneous transmissions. The current installer, inspected unified INI and snapshot use the corrected vector paths. Paired-event retries are an application bridge feature, not a change to the radio reception model.
