# PROVISIONAL decisions, review before 2.2.0 (2026-12-23, tree 1a33d82 against v2.1.1; read-only)

Found by frontmatter: 17. All outputs below were run on both versions.
M = MultiInterval, F = Fraction, P = M.parse. "mixed" = floats and exact numbers (int/Fraction) in one call.

## (a) changes against 2.1.1: 10
- D-144 fine. mixed %: P('(-2, 4.244776083817099e-257)') % P('(-inf, -2)'): {(-inf, -2.0), (-2, 0]} -> (-inf, 0]. Item 1 overtaken by D-158, item 3 narrowed by its amendment/D-153.
- D-149 LOOK. solve: H (two zeros) 448 -> 119 calls; corner system G 5 -> 11 boxes. Reverses D-20 (f), owner-confirmed 2026-10-03 (Q12, D-78); does not say so.
- D-150 LOOK. P('(0.0, 1.0)') + (M(0) | M(1 - F(1,10**20))): two pieces -> (0.0, 2.0). Item 2: 0.5/-3.0 in ({-1/2}|{0.5})/({-3.0}|{3}): True -> False; against D-138's reason. Item 3 overtaken by D-158.
- D-151 fine. derivative(lambda t: t/1e-170, 1.0): {} -> [1e+170]; newton on a 1e-19 wide Fraction piece round sqrt 2: no end in 8 s -> proved. Item 2 loses a warning.
- D-152 fine. sqr_rev(2.0, M(F('1.41421356237309504880'), F('1.41421356237309504881'))): {} -> [1.4142135623730951]. Item 3 overtaken if narrow IV-75 is built.
- D-153 LOOK (small). M(F(-29,10),2.9).hypot(F(8,5)): [8/5, 3.312099032335839] -> [8/5, 3.3120990323358392). Item 3: M(0.2,1).fma(0, M(F(-4,5),8)): [-4/5, 8] -> [-0.8, 8], a*b+c stays [-4/5, 8].
- D-154 LOOK. tanh' at 20.0: [0.0] -> [1.6993417021166355e-17]. Item 3: derivative(lambda x: (1000 + x*1e-200*1e-200).exp(), M(1.0)): {} with a warning -> [0.0] silent (true about 2e34). Item 4: nested derivative silently wrong (4.0 for 6), old, error left to owner.
- D-155 fine. M(F(49,5), 9.8).sqrt(): [3.1304951684997055] -> [3.1304951684997055, 3.130495168499706). Item 5 (sin/cos) overtaken by D-158.
- D-156 LOOK. M(2,8.3)+M(1.2,F(6,5)): [3.2, 9.5] -> [16/5, 9.5]. Item 4: (-1e23+31.0) in P('[-1e23, 0]') + P('(30, 1e22)'): True -> False; all-float twin stays closed.
- D-157 fine. sqr_rev(M(F(4,5),0.8), M(0,1)): [0.8944271909999159] -> [0.8944271909999159, 0.894427190999916). Item 3 as D-152's; "Left: IV-88" is to be built.

## (b) no change against 2.1.1: 7
D-148 process. Already released: D-122 (2.0.0; done), D-125 (2.1.0), D-126 (no change), D-134 (2.1.0; item 1 overtaken by D-158), D-138, D-139 (2.1.1).
