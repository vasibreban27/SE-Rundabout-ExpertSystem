; Tictac 6.12 - sablonul primit la laborator, adaptat pentru o singura manevra.
(defmodule MAIN (export deftemplate tic))
(deftemplate MAIN::tic)
(defglobal ?*main-in-debug* = FALSE)
(defglobal ?*ag-tic-in-debug* = FALSE)

(defmodule PERCEPT-MANAGER
  (import MAIN deftemplate tic)
  (export deftemplate timp ag_percept))
(defglobal ?*sim-in-debug* = FALSE)
(defglobal ?*percepts-in-debug* = FALSE)
(defglobal ?*perceptsDir* = "./percepts/scene1/")
(defglobal ?*nr-cadre* = 30)
(deftemplate PERCEPT-MANAGER::timp (slot valoare (type INTEGER)))
(deftemplate PERCEPT-MANAGER::ag_percept
  (slot percept_pname) (slot percept_pval) (slot percept_pobj))

(defmodule AGENT
  (import PERCEPT-MANAGER deftemplate timp ag_percept))
(defglobal ?*ag-in-debug* = FALSE)
(defglobal ?*ag-percepts-in-debug* = FALSE)
; Iesire normala: o singura linie lizibila pentru fiecare cadru.
(defglobal ?*ag-readable-output* = TRUE)
; Liniile REASON / DECISION sunt rezervate logurilor si verificarilor automate.
(defglobal ?*ag-technical-output* = FALSE)
; MASURATORI.cmd activeaza automat masurarea si salveaza timpii in rezultate/.
(defglobal ?*ag-measure-time* = FALSE)
; CLIPS autonom foloseste time; lansatorul configureaza perf_counter_ns.
(defglobal ?*ag-clock-function* = time)
(defglobal ?*ag-clock-units-per-second* = 1.0)
; Praguri de proiectare, NU valori impuse ca atare de lege.
(defglobal ?*entry-max-speed-kmh* = 15)
(defglobal ?*min-visibility-m* = 40)
(defglobal ?*min-gap-s* = 5.0)
(deftemplate AGENT::ag_bel
  (slot bel_type (allowed-symbols moment fluent))
  (slot bel_pname) (slot bel_pval) (slot bel_pobj (default ego)))
(deftemplate AGENT::restriction (slot code) (slot object))
(deftemplate AGENT::reason-label (slot code) (slot text))
(deftemplate AGENT::tstart (slot value))
(deftemplate AGENT::measurement (slot frame) (slot seconds))
