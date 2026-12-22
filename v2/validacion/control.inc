* Control de volumen: antirrebote, topes, contador y barra de LED.
R37 p5 btn_up 100k
R38 p5 btn_dn 100k
C23 btn_up 0 100n
C24 btn_dn 0 100n
R39 p5 rst_rc 100k
C25 rst_rc 0 10u
XU6 btn_up up up up_n btn_dn dn 0 dn_n dn reset rst_rc nc_u6 0 p5 U_HC14
* U7: TOP_N = NAND(Q0,Q1,Q2); CLK_UP = NAND(UP,TOP_N,DN_N); CLK_DN = NAND(DN,NZ,UP_N)
XU7 q0 q1 up top_n dn_n clk_up 0 clk_dn dn nz up_n top_n q2 p5 U_HC10
XU8 0 q1 q0 clk_dn clk_up q2 nc_q3 0 0 0 p5 nc_co nc_bo reset 0 p5 U_HC193
D4 q0 nz D1N4148
D5 q1 nz D1N4148
D6 q2 nz D1N4148
R40 nz 0 10k
* conversor de 3 bits para la barra: V = 0,75 V + 0,5 V*k
R41 q2 dac 10k
R42 q1 dac 20k
R43 q0 dac 40.2k
R44 p5 dac 26.7k
R45 dac 0 26.7k
XU9 led1 0 p12 0 dac p5 lref 0 p12 nc_l10 nc_l9 led8 led7 led6 led5 led4 led3 led2 LM3914
R46 lref 0 2.2k
D7 p5 led1 LVERD
D8 p5 led2 LVERD
D9 p5 led3 LVERD
D10 p5 led4 LAMAR
D11 p5 led5 LAMAR
D12 p5 led6 LAMAR
D13 p5 led7 LROJO
D14 p5 led8 LROJO
C26 p5 0 100n
C27 p5 0 100n
C28 p5 0 100n
C29 p12 0 100n
C30 p5 0 10u
