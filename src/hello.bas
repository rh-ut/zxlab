  10 REM zxlab: Hallo Spectrum (Sinclair BASIC)
  20 BORDER 1: PAPER 0: INK 7: BRIGHT 1: CLS
  30 FOR i=0 TO 7
  40 PRINT AT 1+i,i+2; PAPER i; INK 9;"  ZX SPECTRUM LEBT!  "
  50 NEXT i
  60 PRINT AT 11,3; INK 6;"  Hallo aus dem zxlab  "
  70 PRINT AT 13,3; INK 5;"BASIC -> zmakebas -> .tap"
  80 FOR x=0 TO 255 STEP 6
  90 PLOT INK 4;x,0: DRAW INK 4;255-2*x,47
 100 NEXT x
 120 PRINT #0;AT 1,8; FLASH 1;" Taste druecken "
 130 PAUSE 0
 140 BORDER 7: PAPER 7: INK 0: BRIGHT 0: CLS
 150 PRINT "Bereit. LIST2 zeigt das Programm."
