; Manevra unica: patrundere in sens giratoriu semnalizat, nesemaforizat.
; Toate conditiile de decizie sunt in LHS. Niciun IF in RHS.

; R01 - refuz preventiv; lipsa informatiei nu devine permisiune.
(defrule AGENT::init-entry
  (declare (salience 89))
  (timp (valoare ?t))
  (decision-phase)
=>
  (assert (ag_bel (bel_type moment) (bel_pobj ego)
    (bel_pname roundabout-entry-maneuver) (bel_pval prohibited))))

; R02 - starea si acoperirea senzorilor, existenta masurarilor esentiale.
(defrule AGENT::incomplete-context
  (timp (valoare ?t))
  (decision-phase)
  (or
    (not (ag_bel (bel_pobj sensors1) (bel_pname health) (bel_pval ok)))
    (ag_bel (bel_pobj sensors1) (bel_pname health) (bel_pval degraded))
    (not (ag_bel (bel_pobj sensors1) (bel_pname coverage) (bel_pval complete)))
    (ag_bel (bel_pobj sensors1) (bel_pname coverage) (bel_pval partial))
    (not (ag_bel (bel_pobj ego) (bel_pname speed_kmh)
      (bel_pval ?v&:(numberp ?v)&:(>= ?v 0))))
    (not (ag_bel (bel_pobj road1) (bel_pname visibility_m)
      (bel_pval ?d&:(numberp ?d)&:(>= ?d 0))))
    (not (ag_bel (bel_pobj entry1) (bel_pname state) (bel_pval free|blocked))))
=>
  (assert (restriction (code date_insuficiente) (object sensors1))))

; R03 - recunoasterea unui sens giratoriu semnalizat este obligatorie.
(defrule AGENT::unconfirmed-roundabout
  (timp (valoare ?t))
  (decision-phase)
  (or
    (not (ag_bel (bel_pobj roundabout1) (bel_pname recognized) (bel_pval yes)))
    (ag_bel (bel_pobj roundabout1) (bel_pname recognized) (bel_pval no)))
=>
  (assert (restriction (code sens_neconfirmat) (object roundabout1))))

; R04 - interogarea vizeaza linia de intrare, nu circulatia in interior.
(defrule AGENT::outside-entry-area
  (timp (valoare ?t))
  (decision-phase)
  (or
    (not (ag_bel (bel_pobj ego) (bel_pname zone) (bel_pval entry_line)))
    (ag_bel (bel_pobj ego) (bel_pname zone) (bel_pval approach|inside_circle)))
=>
  (assert (restriction (code in_afara_zonei_de_intrare) (object ego))))

; R05 - prag tehnic pentru apropierea controlata; OUG 195/2002 art. 56.
(defrule AGENT::entry-speed-too-high
  (timp (valoare ?t))
  (decision-phase)
  (ag_bel (bel_pobj ego) (bel_pname speed_kmh)
    (bel_pval ?v&:(numberp ?v)&:(> ?v ?*entry-max-speed-kmh*)))
=>
  (assert (restriction (code viteza_prea_mare) (object ego))))

; R06 - prudenta tehnica: nu se autorizeaza intrarea prin zona nevazuta.
(defrule AGENT::insufficient-visibility
  (timp (valoare ?t))
  (decision-phase)
  (ag_bel (bel_pobj road1) (bel_pname visibility_m)
    (bel_pval ?d&:(numberp ?d)&:(< ?d ?*min-visibility-m*)))
=>
  (assert (restriction (code vizibilitate_redusa) (object road1))))

; R07 - interzicerea blocarii intersectiei; OUG 195/2002 art. 57 alin. (3).
(defrule AGENT::blocked-entry
  (timp (valoare ?t))
  (decision-phase)
  (ag_bel (bel_pobj entry1) (bel_pname state) (bel_pval blocked))
=>
  (assert (restriction (code intersectie_blocata) (object entry1))))

; R08 - prioritate vehiculelor deja in sens: art. 57(4), HG 1391 art. 135 d).
; Se considera fiecare vehicul, nu doar cel mai apropiat. 5 s este prag tehnic.
(defrule AGENT::circulating-vehicle-conflict
  (timp (valoare ?t))
  (decision-phase)
  (ag_bel (bel_pobj ?o) (bel_pname isa) (bel_pval vehicle))
  (ag_bel (bel_pobj ?o) (bel_pname location) (bel_pval circulating))
  (ag_bel (bel_pobj ?o) (bel_pname relative_path) (bel_pval conflict))
  (ag_bel (bel_pobj ?o) (bel_pname ttc_s)
    (bel_pval ?s&:(numberp ?s)&:(>= ?s 0)&:(<= ?s ?*min-gap-s*)))
=>
  (assert (restriction (code vehicul_prioritar) (object ?o))))

; R09 - pieton pe sensul propriu, la trecere marcata: HG 1391 art. 135 h).
(defrule AGENT::pedestrian-on-crosswalk
  (timp (valoare ?t))
  (decision-phase)
  (ag_bel (bel_pobj ?o) (bel_pname isa) (bel_pval pedestrian))
  (ag_bel (bel_pobj ?o) (bel_pname location) (bel_pval on_crosswalk))
  (ag_bel (bel_pobj ?o) (bel_pname relative_path) (bel_pval conflict))
  (ag_bel (bel_pobj ?o) (bel_pname crossing) (bel_pval ?c))
  (ag_bel (bel_pobj ?c) (bel_pname isa) (bel_pval marked_crosswalk))
=>
  (assert (restriction (code pieton_prioritar) (object ?o))))

; R10 - obstacol in traiectoria de patrundere, politica preventiva.
(defrule AGENT::obstacle-on-entry-path
  (timp (valoare ?t))
  (decision-phase)
  (ag_bel (bel_pobj ?o) (bel_pname isa) (bel_pval obstacle))
  (ag_bel (bel_pobj ?o) (bel_pname relative_path) (bel_pval conflict))
=>
  (assert (restriction (code obstacol_pe_traiectorie) (object ?o))))

; R11 - un obiect observat dar descris incomplet nu este ignorat.
(defrule AGENT::incomplete-object
  (timp (valoare ?t))
  (decision-phase)
  (or
    (and
      (ag_bel (bel_pobj ?o) (bel_pname isa) (bel_pval vehicle))
      (or
        (not (ag_bel (bel_pobj ?o) (bel_pname location) (bel_pval circulating|exited)))
        (not (ag_bel (bel_pobj ?o) (bel_pname relative_path) (bel_pval conflict|clear)))
        (not (ag_bel (bel_pobj ?o) (bel_pname ttc_s)
          (bel_pval ?x&:(numberp ?x)&:(>= ?x 0))))))
    (and
      (ag_bel (bel_pobj ?o) (bel_pname isa) (bel_pval pedestrian))
      (or
        (not (ag_bel (bel_pobj ?o) (bel_pname location) (bel_pval on_crosswalk|sidewalk|cleared)))
        (not (ag_bel (bel_pobj ?o) (bel_pname relative_path) (bel_pval conflict|clear)))
        (not (ag_bel (bel_pobj ?o) (bel_pname crossing) (bel_pval ?c)))
        (and
          (ag_bel (bel_pobj ?o) (bel_pname crossing) (bel_pval ?c2))
          (not (ag_bel (bel_pobj ?c2) (bel_pname isa) (bel_pval marked_crosswalk))))))
    (and
      (ag_bel (bel_pobj ?o) (bel_pname isa) (bel_pval obstacle))
      (not (ag_bel (bel_pobj ?o) (bel_pname relative_path) (bel_pval conflict|clear)))))
=>
  (assert (restriction (code obiect_incomplet) (object ?o))))

; R12 - permisiune numai dupa toate verificarile, executata dupa restrictii.
(defrule AGENT::validate-roundabout-entry
  (declare (salience -10))
  (timp (valoare ?t))
  (decision-phase)
  ?f <- (ag_bel (bel_type moment) (bel_pobj ego)
    (bel_pname roundabout-entry-maneuver) (bel_pval prohibited))
  (ag_bel (bel_pobj roundabout1) (bel_pname recognized) (bel_pval yes))
  (ag_bel (bel_pobj ego) (bel_pname zone) (bel_pval entry_line))
  (ag_bel (bel_pobj ego) (bel_pname speed_kmh)
    (bel_pval ?v&:(numberp ?v)&:(>= ?v 0)&:(<= ?v ?*entry-max-speed-kmh*)))
  (ag_bel (bel_pobj road1) (bel_pname visibility_m)
    (bel_pval ?d&:(numberp ?d)&:(>= ?d ?*min-visibility-m*)))
  (ag_bel (bel_pobj sensors1) (bel_pname health) (bel_pval ok))
  (ag_bel (bel_pobj sensors1) (bel_pname coverage) (bel_pval complete))
  (ag_bel (bel_pobj entry1) (bel_pname state) (bel_pval free))
  (not (restriction))
=>
  (retract ?f)
  (assert (ag_bel (bel_type moment) (bel_pobj ego)
    (bel_pname roundabout-entry-maneuver) (bel_pval allowed))))
