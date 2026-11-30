#pragma once
#include <stdint.h>
void actuatorsBegin();
void pumpSet(bool on);
bool pumpIsOn();
void feederSetStopUs(int us);       // bench trim of SERVO_STOP_US without re-uploading
void feederHoldStop(uint32_t ms);  // send the stop pulse for ms, to see if the servo creeps
void feederRun(uint8_t portion, uint16_t spinMs);   // continuous: spin for spinMs; positional: sweep PORTION_DEG[portion]
