; Succesiunea modulelor ramane cea din Tictac 6.12.
(defrule MAIN::succesiunePM
  ?lista <- (secventa PERCEPT-MANAGER $?rest)
=>
  (retract ?lista)
  (assert (secventa $?rest PERCEPT-MANAGER))
  (assert (tic))
  (focus PERCEPT-MANAGER))

(defrule MAIN::succesiuneNonPM
  ?lista <- (secventa ?urm&~PERCEPT-MANAGER $?rest)
=>
  (retract ?lista)
  (assert (secventa $?rest ?urm))
  (focus ?urm))
