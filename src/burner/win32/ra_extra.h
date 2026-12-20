#pragma once
// Limit the experimental depths to the tested driver IDs.
inline bool ExtraRunAhead(int hardware)
{
    if (hardware != HARDWARE_CAPCOM_CPS1 && hardware != HARDWARE_CAPCOM_CPS3) return false;
    static const bool sf2 = []{ char v[2]={}; return GetEnvironmentVariableA("FBNEO_SF2_TRIAL",v,2)==1 && v[0]=='1'; }();
    static const bool sf3 = []{ char v[2]={}; return GetEnvironmentVariableA("FBNEO_SF3_TRIAL",v,2)==1 && v[0]=='1'; }();
    const char* id = BurnDrvGetTextA(DRV_NAME);
    if (!id) return false;
    if (hardware==HARDWARE_CAPCOM_CPS1)
        return sf2 && (!strcmp(id,"sf2j") || !strcmp(id,"sf2cejc") || !strcmp(id,"sf2hfj"));
    return sf3 && (!strcmp(id,"sfiii3nr1") || !strcmp(id,"sfiii2j") || !strcmp(id,"sfiiij"));
}
