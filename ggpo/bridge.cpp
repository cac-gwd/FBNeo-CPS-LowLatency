// Adapter for GGPO 7ddadef8546a7d99ff0b3530c6056bc8ee4b9c0a. One queue per peer process.
#include "types.h"
#include "input_queue.h"
static InputQueue remote(2);
extern "C" __declspec(dllexport) int queue(int cmd,int frame,int buttons) {
    GameInput in={};
    switch(cmd) {
    case 0: remote.Init(1,2); return 0;
    case 1:
        in.init(frame,(char*)&buttons,2);
        remote.AddInput(in);
        if(frame>=32) remote.DiscardConfirmedFrames(frame-32);
        return remote.GetFirstIncorrectFrame();
    case 2:
        remote.GetInput(frame,&in);
        return (unsigned char)in.bits[0] | ((unsigned char)in.bits[1]<<8);
    case 3: remote.ResetPrediction(frame);return 0;
    default:return -2;
    }
}