#Requires AutoHotkey v2.0
#SingleInstance Force
; Double-tap Right Shift in the target window to replay Claude's last spoken line.
; Double-tap again while it plays to stop it.

TARGET := "ahk_exe WindowsTerminal.exe"                      ; window where the hotkey is active
CABIN := 'C:\path\to\cabin\.venv\Scripts\pythonw.exe'        ; pythonw keeps the console hidden
DOUBLE_TAP_MS := 400   ; max gap between the two taps
TAP_MAX_MS := 250      ; a press held longer than this isn't a tap

shiftLastTap := 0
shiftDownAt := 0

#HotIf WinActive(TARGET)
~RShift:: {
    global shiftDownAt
    if !shiftDownAt
        shiftDownAt := A_TickCount
}

~RShift up:: {
    global shiftLastTap, shiftDownAt
    held := A_TickCount - shiftDownAt
    shiftDownAt := 0
    ; ignore Shift used for capitals/combos, or held down
    if (A_PriorKey != "RShift" || held > TAP_MAX_MS)
        return
    if (A_TickCount - shiftLastTap <= DOUBLE_TAP_MS) {
        shiftLastTap := 0
        Run('"' CABIN '" -m cabin replay', , "Hide")
    } else {
        shiftLastTap := A_TickCount
    }
}
#HotIf
