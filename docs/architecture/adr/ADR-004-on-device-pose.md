# ADR-004: On-device pose estimation with pure rep counters

> **Rewrite: Gelorenz D. Sta. Ana**

- **Status:** Accepted (v1.0.0)
- **Deciders:** Team Apollo

## Context

Counting reps from video needs pose landmarks. Sending video to a server would:
- cost bandwidth;
- add delay;
- create a serious privacy risk, since it is video of a person's body.

## Decision

1. Run MediaPipe Pose and OpenCV on the player's own computer (`src/pose/camera.py`).
2. Keep the counting logic pure and free of OpenCV (`src/pose/counters.py`). Each exercise is a reading function plus thresholds. The counter's state machine is:
   - **top → full depth → top**;
   - with hysteresis;
   - with minimum and maximum rep times.
3. Skip frames with bad form or no visible person. They are never counted, and they never reset the count.
4. Only the rep count is logged. Video and landmarks never leave the device.

## Consequences

- **Good:** the counters are tested with synthetic poses and with recorded real sets replayed from CSV (`tests/sessions/`). Counts match what was done, for example 10/10 push-ups.
- **Good:** no video ever reaches the server (NFR-12).
- **Cost:** the feature is desktop-only. MediaPipe is not packaged for the Flet Android build.
