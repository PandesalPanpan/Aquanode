#pragma once
// pH buffer calibration math (no hardware): which saved point a new buffer replaces, and the line
// pH = slope * V + offset through the saved points. Same rules as web/src/data/calibration.js.
#include <math.h>
#include "model.h"

// A buffer within PH_SAME_BUFFER of a saved one replaces it (measured again). Otherwise it fills the
// empty slot, or replaces the older of the two points.
inline uint8_t phSlotFor(const Calibration& c, float buffer) {
  for (uint8_t i = 0; i < c.phCount; i++)
    if (fabsf(c.ph[i].buffer - buffer) < PH_SAME_BUFFER) return i;
  if (c.phCount < 2) return c.phCount;
  return c.ph[0].ts <= c.ph[1].ts ? 0 : 1;
}

// One point: keep the default slope and move the line through it (fixes most of the error).
// Two points: the straight line through both. Returns nullptr if OK, else why the fit is refused.
inline const char* phFit(const CalPoint* pts, uint8_t n, float& slope, float& offset) {
  if (n == 0) return "no buffer measured";
  if (n == 1) {
    slope = PH_SLOPE;
    offset = pts[0].buffer - slope * pts[0].v;
    return nullptr;
  }
  const float dv = pts[0].v - pts[1].v;
  if (fabsf(dv) < PH_MIN_DELTA_V)
    return "the probe gave the same voltage in both buffers: check that it is plugged in and was moved to the other buffer";
  const float s = (pts[0].buffer - pts[1].buffer) / dv;
  if (s > 0) return "higher pH gave a higher voltage, the opposite of this probe: check that the buffer values match the cups";
  if (-s < PH_SLOPE_MIN || -s > PH_SLOPE_MAX)
    return "the two readings are too far from a normal pH probe: rinse the probe, wait for a steady voltage, and measure both buffers again";
  slope = s;
  offset = pts[0].buffer - s * pts[0].v;
  return nullptr;
}
