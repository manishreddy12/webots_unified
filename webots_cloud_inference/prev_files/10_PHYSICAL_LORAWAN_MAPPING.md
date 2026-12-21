> Inherited baseline reference. This variant has now been tested independently; see its TEST_RESULTS.md. Its current inference policy, required models and setup are defined in the [variant README](../README.md).

# Mapping the demo to physical LoRaWAN

## Physical architecture

```mermaid
flowchart LR
  S[Camera or accelerometer] --> E[Edge processor and local model]
  E --> R[LoRaWAN end-device stack and radio]
  R --> G[LoRa concentrator gateway]
  G --> N[LoRaWAN network server]
  N --> A[Application integration or decoder]
  A --> M[MQTT]
  M --> C[Existing Flask cloud and database]
  E --> H[Separate IP image upload]
  H --> C
```

This is a proposed hardware mapping, not the current deployment. The real gateway needs an RF concentrator and backhaul; adding a radio icon to Webots does not create one. A physical packet forwarder receives concentrator packets and exchanges uplinks/downlinks with a network server over IP. LoRa Basics Station is one implementation. [Semtech Basics Station documentation](https://doc.sm.tc/station/)

## Component correspondence

| Current prototype | Physical counterpart | Required work |
|---|---|---|
| Webots camera and Accelerometer | Installed camera and vibration sensor | Sensor drivers, mounting, calibration and captured data |
| Host YOLO11n and 1D CNN controllers | Edge compute boards running deployed models | Select a device, convert/profile models and measure actual latency/power |
| FLoRA node | End device with LoRa transceiver and LoRaWAN firmware | Radio driver, protocol stack, identity and activation |
| FLoRA radio medium | RF environment, antennas and interference | Survey propagation and measure link performance |
| FLoRA gateway | Multi-channel LoRaWAN concentrator gateway | Configure region, antenna, gateway identity and IP connectivity |
| FLoRA NetworkServerApp | Operational LoRaWAN network server | Configure device profiles, activation/security, routing and downlinks |
| Shared output files | Network-server application integration | Replace file polling with the selected server's supported application output |
| cloud_adapter.py | Application decoder/translator | Preserve cloud JSON contract while changing ingress |
| Host image files and HTTP | Reachable image upload/storage service | Replace filesystem sidecar dependency and provide durable evidence URLs |
| Existing local Flask service | Local or hosted application service | Keep API/schema, then configure deployment addressing and persistence |

The MQTT/cloud boundary is the useful reuse point. Radio reception and network-server internals can change while the application events retain their identity, class and image reference.

## Physical configuration record

A hardware implementation should maintain the following project-specific configuration record. The current simulator has not provisioned these real identities or credentials.

| Item | Record before commissioning |
|---|---|
| Region and protocol versions | Chosen LoRaWAN version and matching regional-parameter version for the deployment country |
| End-device identity | Unique DevEUI and application/join identifiers required by the selected activation/version |
| Activation | OTAA or deliberately managed ABP, with stack/server configuration kept consistent |
| Secrets | Root/session keys stored securely; never copy real keys into docs or logs |
| Radio profile | Channel plan, enabled channels, supported data rates, initial power, ADR policy and antenna parameters |
| MAC behavior | Device class, receive-window settings, confirmed/unconfirmed policy, retries and persistent counters |
| Application payload | Versioned codec, application port, byte order, unit conversion and maximum payload for each supported data rate |
| Gateway | Gateway identity, correct frequency hardware, concentrator configuration and network-server connection |
| Backhaul | Supported gateway protocol, endpoint, authentication/certificates and network reachability |
| Application routing | Network-server integration, decoder, MQTT topic and device-to-zone mapping |
| Evidence path | Image upload endpoint, reference lifetime, cloud reachability and event-to-image correlation |

LoRaWAN's link-layer specification defines protocol behavior; regional parameters specify region-dependent radio profiles. Check the selected protocol and regional documents together rather than copying simulator values into firmware. [LoRa Alliance TS001](https://resources.lora-alliance.org/technical-specifications/ts001-1-0-4-lorawan-l2-1-0-4-specification), [LoRa Alliance RP002 regional parameters](https://resources.lora-alliance.org/technical-specifications/rp002-1-0-5-lorawan-regional-parameters)

For a deployment in India, evaluate the applicable IN865 profile and current local requirements. The demo's 868 MHz initial carrier is inherited from a simulation default and does not specify an India deployment plan. This guide intentionally does not invent legal power limits, duty-cycle settings or a complete channel list. Select and document those from the current applicable official requirements before enabling a real transmitter.

## Classes, activation and security

Class A, B and C refer to downlink reception behavior, not to camera/object classes. OTAA and ABP are activation approaches, not model inference modes. A complete physical system must preserve the corresponding protocol identities, frame state and cryptographic processing. The current bridge's UUID, category and 36-byte struct are application data, not substitutes for LoRaWAN headers, MIC, encryption or activation. Use the selected device stack and network server to implement those functions. [LoRaWAN L2 specification](https://resources.lora-alliance.org/technical-specifications/ts001-1-0-4-lorawan-l2-1-0-4-specification)

## Migration sequence

1. Keep the current local cloud as the application baseline. Save representative camera and vibration JSON events and verify they still store/display correctly.
2. Bring up one physical end device and gateway with the selected server using a small known payload. Confirm both network-server receipt and application receipt.
3. Implement the compact codec on the device and decoder at the integration boundary. Check supported payload sizes and scheduling at the slowest supported data rate.
4. Add actual sensor inference. Send summaries over LoRaWAN and image evidence over a separate IP link. Replace host-only metadata joins with an explicit application/evidence contract.
5. Test downlinks/retries, duplicate handling, clock behavior, outage recovery and image availability. Measure actual RF delivery and energy; do not reuse simulated results as hardware measurements.
6. Add the second device, stable zone mapping and shared scenario correlation. Record end-to-end UUIDs and observed latencies through the cloud database.

These are future implementation tasks. There is no physical LoRaWAN gateway, radio, activation service or production network-server deployment included in the current prototype.
