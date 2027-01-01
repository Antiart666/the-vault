# the-vault

`python index.py` skriver även `robots.txt`, `sitemap.xml` och sätter title,
description och canonical i alla sidor. Byter sajten adress ändras `SITE_URL` i `index.py`.

Besöksräknaren använder den publika tjänsten Abacus och en lokal webbläsarflagga.
Antalet är ungefärligt: rensad webbplatsdata, privata fönster och olika enheter
räknas separat, och en publik räknare kan manipuleras.