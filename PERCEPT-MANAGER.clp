(defrule PERCEPT-MANAGER::hk-ag_percepts
  (tic)
  ?f <- (ag_percept)
=>
  (retract ?f))

(defrule PERCEPT-MANAGER::advance-time-percepts
  (declare (salience -95))
  ?tc <- (tic)
  ?tp <- (timp (valoare ?t&:(< ?t ?*nr-cadre*)))
=>
  (retract ?tp ?tc)
  (bind ?nt (+ ?t 1))
  (assert (timp (valoare ?nt)))
  (if (eq ?*sim-in-debug* TRUE) then
    (printout t "   PERCEPT-MANAGER: timp = " ?nt crlf))
  (load-facts (str-cat ?*perceptsDir* "t" ?nt ".clp")))

; Oprire explicita: nu se incearca incarcarea fisierului t31.clp.
(defrule PERCEPT-MANAGER::stop-at-end
  (declare (salience -96))
  ?tc <- (tic)
  (timp (valoare ?t&:(>= ?t ?*nr-cadre*)))
=>
  (retract ?tc)
  (printout t "SFARSIT scenariu: " ?t " cadre." crlf)
  (halt))
