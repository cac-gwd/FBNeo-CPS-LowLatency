#pragma once
#include "ra_extra.h"
// Only read/write on driver transitions and menu commands, never in RunFrame.
namespace RaProfiles {
inline bool enabled() {
    char v[2] = {};
    return GetEnvironmentVariableA("FBNEO_RA_PROFILES", v, 2) == 1 && v[0] == '1';
}
inline bool extra() { return bDrvOkay && ExtraRunAhead(BurnDrvGetHardwareCode() & HARDWARE_PUBLIC_MASK); }
inline bool eligible() {
    return bDrvOkay && (extra() || (BurnDrvGetHardwareCode() & HARDWARE_PUBLIC_MASK) == HARDWARE_CAPCOM_CPS2)
        && !(BurnDrvGetFlags() & BDF_RUNAHEAD_DISABLED);
}
inline bool path(wchar_t* out) {
    DWORD size = GetModuleFileNameW(NULL,out,MAX_PATH);
    if (!size || size>=MAX_PATH) return false;
    wchar_t* sep=wcsrchr(out,L'\\');
    if (!sep || sep-out+25>=MAX_PATH) return false;
    wcscpy(sep+1,L"config\\runahead.ini");
    return true;
}
inline int read(const wchar_t* section,const wchar_t* key,int fallback) {
    wchar_t file[MAX_PATH], v[8]={};
    if (path(file) && GetPrivateProfileStringW(section,key,L"",v,8,file)==1 && v[0]>=L'0' && v[0]<=L'2') return v[0]-L'0';
    return fallback;
}
inline void game(wchar_t* id) {
    MultiByteToWideChar(CP_ACP,0,BurnDrvGetTextA(DRV_NAME),-1,id,64);
}
inline void load() {
    if (!enabled()) return;
    bRunAhead=0;
    if (!eligible()) return;
    wchar_t id[64]={};
    game(id);
    bRunAhead=read(L"game",id,read(L"recommended",id,extra()?0:read(L"global",L"depth",0)));
}
inline void choose(HWND owner) {
    if (!enabled()) { bRunAhead=!bRunAhead; return; }
    wchar_t id[64]={}, title[128]={},file[MAX_PATH]={};
    char lang[8]={};
    GetEnvironmentVariableA("FBNEO_RA_LANG",lang,sizeof(lang));
    const bool ja=lang[0]=='j' && lang[1]=='a';
    const bool active=eligible();
    int local=-1,global=read(L"global",L"depth",0);
    HMENU popup=CreatePopupMenu();
    if (!popup) return;
    if (active) {
        game(id);
        local=read(L"game",id,-1);
        const int recommended = read(L"recommended",id,-1);
        const wchar_t* mode = local>=0 ? (ja?L"手動":L"Manual") :
            recommended>=0 ? (ja?L"推奨":L"Recommended") : (ja?L"既定":L"Default");
        swprintf(title,128,ja?L"%ls   設定: %dF (%ls)":L"%ls   Setting: %dF (%ls)",id,bRunAhead,mode);
        AppendMenuW(popup,MF_GRAYED,0,title);
        if (recommended>=0)
            swprintf(title,128,ja?L"検証済み   推奨: %dF":L"Verified   Recommended: %dF",recommended);
        else
            wcscpy(title,ja?L"未検証   推奨値なし":L"Unverified   No recommendation");
        AppendMenuW(popup,MF_GRAYED,0,title);
        for (int i=0;i<3;i++) {
            swprintf(title,128,L"%ls   %dF",id,i);
            AppendMenuW(popup,MF_STRING|(i==local?MF_CHECKED:0),1+i,title);
        }
        swprintf(title,128,recommended>=0?(ja?L"推奨に戻す (%dF)":L"Use recommended (%dF)"):(ja?L"既定に戻す (%dF)":L"Use default (%dF)"),read(L"recommended",id,extra()?0:global));
        AppendMenuW(popup,MF_STRING|(local<0?MF_CHECKED:0),4,title);
        AppendMenuW(popup,MF_SEPARATOR,0,NULL);
    }
    for (int i=0;i<3;i++) {
        swprintf(title,128,ja?L"未検証のCPS2用の既定値   %dF":L"Default for unverified CPS2 games   %dF",i);
        AppendMenuW(popup,MF_STRING|(global==i?MF_CHECKED:0),5+i,title);
    }
    POINT pt={}; GetCursorPos(&pt);
    int cmd=TrackPopupMenu(popup,TPM_RETURNCMD|TPM_NONOTIFY|TPM_RIGHTBUTTON,pt.x,pt.y,0,owner,NULL);
    DestroyMenu(popup);
    if (cmd<1 || cmd>7) return;
    wchar_t value[]={static_cast<wchar_t>(L'0'+(cmd>=5?cmd-5:cmd-1)),0};
    if (!path(file) || !WritePrivateProfileStringW(cmd>=5?L"global":L"game",cmd>=5?L"depth":id,cmd==4?NULL:value,file)) {
        MessageBoxW(owner,ja?L"設定を保存できません":L"Cannot save config\\runahead.ini",L"RunAhead",MB_ICONERROR);
        return;
    }
    load();
}
}
