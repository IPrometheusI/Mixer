* Entrada de +-12 V, protección contra inversión y tensiones de la lógica.
D1 p12_in p12 D1N5822
D2 n12 n12_in D1N5822
C31 p12 0 1000u
C32 0 n12 1000u
XU10 p12 0 p5 L7805
C33 p12 0 100n
C34 p5 0 10u
R47 n5 n12 1k
D3 n5 0 D1N5231
