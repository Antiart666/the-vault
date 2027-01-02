# the-vault

`python index.py` skriver även `robots.txt`, `sitemap.xml` och sätter title,
description och canonical i alla sidor. Byter sajten adress ändras `SITE_URL` i `index.py`.
Navigering och externa länkar definieras i `index.py`; byggskriptet synkroniserar
även menyn på äldre och skyddade sidor utan att skriva över deras innehåll.
Engelskspråkiga texter och äldre sidvarianter listas i `english-pages.json`;
byggskriptet märker deras rubriker och länkar med den gemensamma `ENG`-markeringen.
Alla sidor delar samma mobilmeny med direkta länkar; desktopmenyn behåller rullgardinerna.
På mobilen öppnar och stänger bokloggan menyn.

`robots.txt` tillåter vanliga sökmotorer men avvisar angivna AI-bottar.
Sidorna märks även med `noai`, `noimageai` och copyright. Detta är signaler
till bottar som väljer att respektera dem, inte ett tekniskt kopieringsskydd.

Besöksräknaren använder den publika tjänsten Abacus och en lokal webbläsarflagga.
Antalet är ungefärligt: rensad webbplatsdata, privata fönster och olika enheter
räknas separat, och en publik räknare kan manipuleras.