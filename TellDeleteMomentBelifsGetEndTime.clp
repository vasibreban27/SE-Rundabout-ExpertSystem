; Formatarea explicatiilor foloseste dictionarul static din initials.clp.
; Aceasta functie construieste numai textul; nu ia decizii.
(deffunction AGENT::restriction-text ()
  (bind ?text "")
  (bind ?separator "")
  (do-for-all-facts ((?r restriction)) TRUE
    (bind ?labels (find-all-facts ((?label reason-label)) (eq ?label:code ?r:code)))
    (bind ?text (str-cat ?text ?separator (fact-slot-value (nth$ 1 ?labels) text)))
    (bind ?separator "; "))
  (return ?text))

; Explicatiile tehnice sunt capturate doar in modul de raportare automata.
(defrule AGENT::tell-restriction
  (declare (salience -49))
  (decision-phase)
  (timp (valoare ?t))
  (restriction (code ?c) (object ?o))
  (test (eq ?*ag-technical-output* TRUE))
=>
  (printout t "REASON;" ?t ";" ?c ";" ?o crlf))

(defrule AGENT::tell
  (declare (salience -50))
  (decision-phase)
  (timp (valoare ?t))
  (ASK ?prop)
  (ag_bel (bel_type moment) (bel_pobj ego) (bel_pname ?prop) (bel_pval ?v))
  (test (eq ?*ag-technical-output* TRUE))
=>
  (printout t "DECISION;" ?t ";" ?prop ";" ?v crlf))

(defrule AGENT::tell-permis
  (declare (salience -50))
  (decision-phase)
  (timp (valoare ?t))
  (ASK ?prop)
  (ag_bel (bel_type moment) (bel_pobj ego) (bel_pname ?prop) (bel_pval allowed))
  (test (eq ?*ag-readable-output* TRUE))
=>
  (printout t "Cadrul " ?t ": PERMIS - poate patrunde in sensul giratoriu." crlf))

(defrule AGENT::tell-interzis
  (declare (salience -50))
  (decision-phase)
  (timp (valoare ?t))
  (ASK ?prop)
  (ag_bel (bel_type moment) (bel_pobj ego) (bel_pname ?prop) (bel_pval prohibited))
  (not (ag_bel (bel_pobj ego) (bel_pname zone) (bel_pval approach|inside_circle)))
  (test (eq ?*ag-readable-output* TRUE))
=>
  (printout t "Cadrul " ?t ": INTERZIS - asteapta, nu patrunde: " (restriction-text) "." crlf))

(defrule AGENT::tell-apropiere
  (declare (salience -50))
  (decision-phase)
  (timp (valoare ?t))
  (ASK ?prop)
  (ag_bel (bel_type moment) (bel_pobj ego) (bel_pname ?prop) (bel_pval prohibited))
  (ag_bel (bel_pobj ego) (bel_pname zone) (bel_pval approach))
  (test (eq ?*ag-readable-output* TRUE))
=>
  (printout t "Cadrul " ?t ": INTERZIS - inca se apropie: " (restriction-text) "." crlf))

(defrule AGENT::tell-deja-in-sens
  (declare (salience -50))
  (decision-phase)
  (timp (valoare ?t))
  (ASK ?prop)
  (ag_bel (bel_type moment) (bel_pobj ego) (bel_pname ?prop) (bel_pval prohibited))
  (ag_bel (bel_pobj ego) (bel_pname zone) (bel_pval inside_circle))
  (test (eq ?*ag-readable-output* TRUE))
=>
  (printout t "Cadrul " ?t ": INTERZIS - automobilul este deja in sens; intrarea nu se mai aplica." crlf))

(defrule AGENT::hk-eliminate-momentan-current-bel
  (declare (salience -85))
  ?f <- (ag_bel (bel_type moment))
=>
  (retract ?f))

(defrule AGENT::hk-restrictions
  (declare (salience -86))
  ?f <- (restriction)
=>
  (retract ?f))

; Ca in Tictac, se masoara copierea perceptiilor, inferenta, output si curatare.
; NU se includ incarcarea fisierului tN si parsarea regulilor / pornirea Python.
(defrule AGENT::time_end
  (declare (salience -92))
  (timp (valoare ?t))
  ?f <- (tstart (value ?start))
=>
  ; Diferenta intre nanosecunde intregi, apoi conversie in secunde.
  ; In consola CLIPS autonoma ramane ceasul nativ time (unitate: secunda).
  (bind ?elapsed (/ (- (funcall ?*ag-clock-function*) ?start)
                   ?*ag-clock-units-per-second*))
  (retract ?f)
  (assert (measurement (frame ?t) (seconds ?elapsed)))
  (if (eq ?*ag-measure-time* TRUE) then
    (printout t "TIME;" ?t ";" ?elapsed crlf)))

(defrule AGENT::hk-measurement
  (declare (salience -94))
  ?f <- (measurement)
=>
  (retract ?f))

; Inchide etapa deciziei inainte de stergerea oricarui fapt temporar.
(defrule AGENT::close-decision-phase
  (declare (salience -51))
  ?f <- (decision-phase)
=>
  (retract ?f))
