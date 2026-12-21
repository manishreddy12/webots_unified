> Inherited baseline reference. This variant has now been tested independently; see its TEST_RESULTS.md. Its current inference policy, required models and setup are defined in the [variant README](../../README.md).

# Inspected FLoRA configuration snapshot

These files were copied on 6 December 2026 from `/home/opp_env/flora-perimeter-cloud-inference/simulations` in the installed `opp_env` WSL distribution. They preserve the inspected live configuration inputs; the running simulator reads the WSL originals.

- [omnetpp.ini](omnetpp.ini): network/radio settings, timing and recording.
- [cloudDelays.xml](cloudDelays.xml): simulated backhaul characteristics.
- [energyConsumptionParameters.xml](energyConsumptionParameters.xml): example radio supply/current inputs.

Read [Radio configuration](../09_LORAWAN_CONFIGURATION.md) for NED defaults, unused assignments, asymmetric ADR and hardcoded airtime limitations. A snapshot alone is insufficient to reproduce behavior without the installed source, generated bridge changes and dependency versions.
