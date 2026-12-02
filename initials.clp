(deffacts PERCEPT-MANAGER::initial-time (timp (valoare 0)))
(deffacts MAIN::module-sequence (secventa PERCEPT-MANAGER AGENT))

; Etichetele traduc explicatiile, fara sa participe la decizia rutiera.
(deffacts AGENT::romanian-reasons
  (reason-label (code date_insuficiente) (text "date insuficiente"))
  (reason-label (code sens_neconfirmat) (text "sens giratoriu neconfirmat"))
  (reason-label (code in_afara_zonei_de_intrare) (text "automobilul nu este la intrare"))
  (reason-label (code viteza_prea_mare) (text "viteza prea mare"))
  (reason-label (code vizibilitate_redusa) (text "vizibilitate redusa"))
  (reason-label (code intersectie_blocata) (text "intersectia este blocata"))
  (reason-label (code vehicul_prioritar) (text "vehicul cu prioritate in sens"))
  (reason-label (code pieton_prioritar) (text "pieton pe trecere"))
  (reason-label (code obstacol_pe_traiectorie) (text "obstacol pe traiectorie"))
  (reason-label (code obiect_incomplet) (text "obiect descris incomplet")))
