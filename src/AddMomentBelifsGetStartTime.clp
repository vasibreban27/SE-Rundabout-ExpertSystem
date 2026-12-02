; Limita initiala a masurarii este preluata din sablonul Tictac.
(defrule AGENT::time_start
  (declare (salience 96))
  (timp (valoare ?t))
=>
  (assert (tstart (value (funcall ?*ag-clock-function*))))
  (assert (decision-phase)))

(defrule AGENT::percepts_into_beliefs
  (declare (salience 93))
  (timp (valoare ?t))
  (ag_percept (percept_pobj ?o) (percept_pname ?p) (percept_pval ?v))
=>
  (if (eq ?*ag-percepts-in-debug* TRUE) then
    (printout t "PERCEPT " ?o " " ?p " " ?v crlf))
  (assert (ag_bel (bel_type moment) (bel_pobj ?o)
    (bel_pname ?p) (bel_pval ?v))))
