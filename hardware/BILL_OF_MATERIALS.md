# Bill of materials (as built, first configuration)

Status: **assembled, not yet characterised.** Datasheet values have not been
verified against the purchased units; please check before relying on them.

| Item | Detail | Notes |
|---|---|---|
| Helix | Copper wire Ø3 mm, 20 turns, mean diameter 67.18 mm, pitch 52.77 mm | see `helix_calculator.py` |
| Reflector | Flat plate 250 × 250 × 1.5 mm (aluminium or copper) | about 1.18 λ across |
| Matching strip | Triangular copper plate, 2 cm base × 5 cm height | height ≈ λ/4 (5.28 cm); orientation and spacing to document |
| Panel connector | YINETTECH SMA panel connector | on the reflector |
| Cable 1 | SMA male–female, 15 cm | panel connector → front-end |
| Front-end | Nooelec SAWbird+ H1 (SAW filter + LNA, 1420 MHz) | powered via its micro-USB |
| Cable 2 | SMA male–female, 1 m | front-end → SDR |
| Adapter | Greluma SMA male–male | at the SDR end |
| SDR | Nooelec NESDR SMArt v5 ("RTL-SDR v5") | 0.5 ppm TCXO; USB |
| Host | Lenovo IdeaPad 5, Kubuntu | SDR++, GNU Radio, `nomad-hi` |

Not present yet: common-mode choke, calibration load (50 Ω), VNA characterisation.
