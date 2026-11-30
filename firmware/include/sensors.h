#pragma once
#include "model.h"
void sensorsBegin();                       // also loads the saved Calibration from flash
Reading sensorsRead();
const Calibration& sensorsCalibration();   // what is in use now (sent to the Dashboard in the status)

// Each returns "" when the measurement was saved, else a plain-language reason it was refused.
// Dashboard Commands cal_turbidity / cal_ph, or "cal turbidity" / "cal ph <buffer>" in the Serial Monitor.
String sensorsCalibrateTurbidity();        // turbidity probe in CLEAR water
String sensorsCalibratePh(float buffer);   // pH probe in a buffer of this pH (e.g. 6.86 or 4.01)
void sensorsResetTurbidity();              // back to TURB_V_OFFSET from config.h
void sensorsResetPh();                     // back to PH_SLOPE / PH_OFFSET from config.h
