#NoEnv
#SingleInstance Force
#Persistent
SetTimer, CheckGameActive, 200
SendMode Input

d_count := 0
WalkToggle := false

#IfWinActive ahk_exe sacred.exe

!1::SendInput q   ;drink Potion of Undead Death
!2::SendInput w   ;drink Potion of Mentors
!3::SendInput e   ;drink Potion of Viper's Antidote
!4::SendInput r   ;drink Potion of Concentration

F5::F9    ;quick save
F9::F8    ;quick load

; select and use the 1st skill slot (CA/combo)
$*1::
    SendInput {Blind}6
    Sleep, 20
    SendInput {Blind}{RButton Down}
    KeyWait, 1
    SendInput {Blind}{RButton Up}
return

; select and use the 2nd skill slot (CA/combo)
$*2::
    SendInput {Blind}7
    Sleep, 20
    SendInput {Blind}{RButton Down}
    KeyWait, 2
    SendInput {Blind}{RButton Up}
return

; select and use the 3rd skill slot (CA/combo)
$*3::
    SendInput {Blind}8
    Sleep, 20
    SendInput {Blind}{RButton Down}
    KeyWait, 3
    SendInput {Blind}{RButton Up}
return

; select and use the 4th skill slot (CA/combo)
$*4::
    SendInput {Blind}9
    Sleep, 20
    SendInput {Blind}{RButton Down}
    KeyWait, 4
    SendInput {Blind}{RButton Up}
return

; select and use the 5th skill slot (CA/combo)
$*5::
    SendInput {Blind}0
    Sleep, 20
    SendInput {Blind}{RButton Down}
    KeyWait, 5
    SendInput {Blind}{RButton Up}
return

6::1      ; select the 1st weapon slot
7::2      ; select the 2nd weapon slot
8::3      ; select the 3rd weapon slot
9::4      ; select the 4th weapon slot
0::5      ; select the 5th weapon slot

;toggle inventory while runnung/walking + working alt+tab
Tab::
+Tab::
    SendInput i
return

q::l              ;toggle quest log
e::m              ;toggle global map
v::Tab            ;hold local map
x::f              ;toggle CA (combat arts) menu
                  ;by default 'c' is used for combo menu

;w -> run/attack/pick-up/interact-with-npcs
;alt + w -> walking
;s -> forced normal attack
;f -> forced skill attack

w::LButton

*s::
    While GetKeyState("s", "P")
    {
        SendEvent, {Ctrl Down}
        Sleep, 100
        SendEvent, {LButton Down}
        Sleep, 100
        SendEvent, {LButton Up}
        Sleep, 100
        SendEvent, {Ctrl Up}
        Sleep, 100
    }
return

$*f::
    SendInput {Blind}{LCtrl Down}
    Sleep, 100
    
    while GetKeyState("f", "P")
    {
        SendInput {Blind}{RButton Down}
        Sleep, 100
        SendInput {Blind}{RButton Up}
        Sleep, 1050
    }
    
    SendInput {Blind}{LCtrl Up}
return

$*g::
    WalkToggle := !WalkToggle
    if (WalkToggle)
        SendInput {Blind}{LShift Down}
    else
        SendInput {Blind}{LShift Up}
return

$d::
    d_count := Mod(d_count, 4) + 1
    if (d_count <= 2) {
        SendEvent, {NumpadAdd down}
        Sleep, 100
        SendEvent, {NumpadAdd up}
    } else {
        SendEvent, {NumpadSub down}
        Sleep, 100
        SendEvent, {NumpadSub up}
    }
return

$t::
    CoordMode, Mouse, Client
    MouseGetPos, origX, origY
    MouseMove, 1000, 100, 0
    Sleep, 30
    Click, Down
    Sleep, 60
    Click, Up
    Sleep, 20
    MouseMove, %origX%, %origY%, 0
return

$+t::
    CoordMode, Mouse, Client
    MouseGetPos, origX, origY
    MouseMove, 1000, 100, 0
    Sleep, 30
    Click, Down
    Sleep, 60
    Click, Up
    Sleep, 20
    MouseMove, %origX%, %origY%, 0
return

#IfWinActive

; Monitor the active window and immediately release the Shift hold when not in the game
CheckGameActive:
    IfWinNotActive, ahk_exe sacred.exe
    {
        if (WalkToggle) {
            WalkToggle := false
            SendInput {Blind}{LShift Up}
        }
    }
return