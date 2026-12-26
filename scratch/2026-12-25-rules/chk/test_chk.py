from multiinterval import MultiInterval as M, reverse
def test_active():
    assert str(M.parse('(1.0, 2.0)') / 10) == '[0.1, 0.2)'
    assert str(M.parse('(2.0, 3.0)').sqrt()) == '[1.4142135623730951, 1.7320508075688772]'
    assert str(reverse.mul_rev(10.0, M.parse('(1.0, 2.0)'), M(0, 1))) == '[0.1, 0.2)'
