* Camino de audio estéreo. Mismas referencias y conexiones que el esquemático de KiCad.
XJ1 0 in1_l in1_r 0 0 JACK con={con1}
XJ2 0 in2_l in2_r 0 0 JACK con={con2}
XJ3 0 in3_l in3_r 0 0 JACK con={con3}
XSW1 in1_l sel1_l 0 in1_r sel1_r 0 DPDT pos={sw1}
XSW2 in2_l sel2_l 0 in2_r sel2_r 0 DPDT pos={sw2}
XSW3 in3_l sel3_l 0 in3_r sel3_r 0 DPDT pos={sw3}
* sumadores activos
R1 sel1_l sum_l 10k
R2 sel2_l sum_l 10k
R3 sel3_l sum_l 10k
R4 sel1_r sum_r 10k
R5 sel2_r sum_r 10k
R6 sel3_r sum_r 10k
XU1 mix_l sum_l 0 n12 0 sum_r mix_r p12 U_NE5532
R7 mix_l sum_l 10k
R8 mix_r sum_r 10k
C1 mix_l sum_l 100p
C2 mix_r sum_r 100p
C3 mix_l mixc_l 10u
C4 mix_r mixc_r 10u
* atenuadores de 8 pasos de 6 dB
R9 mixc_l at_l7 2.4k
R10 at_l7 at_l6 1.2k
R11 at_l6 at_l5 634
R12 at_l5 at_l4 300
R13 at_l4 at_l3 150
R14 at_l3 at_l2 75
R15 at_l2 at_l1 39
R16 at_l1 at_l0 20
R17 at_l0 0 20
R18 mixc_r at_r7 2.4k
R19 at_r7 at_r6 1.2k
R20 at_r6 at_r5 634
R21 at_r5 at_r4 300
R22 at_r4 at_r3 150
R23 at_r3 at_r2 75
R24 at_r2 at_r1 39
R25 at_r1 at_r0 20
R26 at_r0 0 20
XU2 at_l4 at_l6 vol_l at_l7 at_l5 reset n5 0 q2 q1 q0 at_l3 at_l0 at_l1 at_l2 p5 CD4051
XU3 at_r4 at_r6 vol_r at_r7 at_r5 reset n5 0 q2 q1 q0 at_r3 at_r0 at_r1 at_r2 p5 CD4051
* el acople después del 4051 evita que la corriente de entrada del LM1875 suene al cambiar de nivel
C5 vol_l bia_l 10u
C6 vol_r bia_r 10u
R27 bia_l 0 30k
R28 bia_r 0 30k
R29 bia_l pa_l 1k
R30 bia_r pa_r 1k
C7 pa_l 0 100p
C8 pa_r 0 100p
* etapas de potencia, ganancia 31
XU4 pa_l fb_l n12 out_l p12 LM1875
XU5 pa_r fb_r n12 out_r p12 LM1875
R31 out_l fb_l 30k
R32 out_r fb_r 30k
R33 fb_l gi_l 1k
R34 fb_r gi_r 1k
C9 gi_l 0 47u
C10 gi_r 0 47u
R35 out_l zb_l 1
R36 out_r zb_r 1
C11 zb_l 0 220n
C12 zb_r 0 220n
* desacoplo
C13 p12 0 100n
C14 0 n12 100n
C15 p12 0 100n
C16 0 n12 100n
C17 p12 0 100n
C18 0 n12 100n
C19 p5 0 100n
C20 0 n5 100n
C21 p5 0 100n
C22 0 n5 100n
