# IV-99 fix round (worktree wf_07180453-2f0-8, on top of 1a124cb)

Must-fix confirmed: `_in_class_of` rebuilt an outward part as a plain OutwardMultiInterval, losing a user's
subclass in the derivative of a power. Fixed: an outward part is returned as is, a nearest one is built in
value's class. Class table (constant class x power form, box of a subclass) now equals 32074b4's.
Docs: newton/solve refuse arithmetic with a Dual.constant (number constant: NestedDerivativeError; a set
constant, bare or wrapped, fails there anyway with TypeError, also without Dual). README line reflowed.
tests: test_autodiff (+10); sabotage: 1a124cb source -> 8 subclass tests red; plain build -> 3 red; no early
return -> left_as_it_is red.
Not done (own task): MultiInterval variable with OutwardMultiInterval constant divisor: `_quotient_rule`
squares a nearest v, derivative can miss (older than IV-99).
