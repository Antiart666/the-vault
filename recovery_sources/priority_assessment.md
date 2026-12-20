# Prioriterad återställningskontroll – uppdaterad 2026-12-20

Detta är en jämförelse mellan åtta Blogger-original i Markdown-arkivet och motsvarande HTML-sidor i GitHub `main`. Ordräkningen är gjord med samma tokeniseringsmetod för alla texter och ska ses som jämförelsevärden, inte som publiceringsmetadata.

## Jämförelse

| Artikel | Blogger-original | Nuvarande HTML | Skillnad |
|---|---:|---:|---:|
| Sex lögner om videovåld | 739 | 688 | -51 |
| Människans gryning | 612 | 507 | -105 |
| Vampyrer | 1 636 | 1 566 | -70 |
| Riktigt otäcka filmer | 2 952 | 2 338 | -614 |
| Dokumentärfilm | 1 517 | 591 | -926 |
| Filmtips till Halloween | 498 | 50 | -448 |
| Exploitation | 2 467 | 1 418 | -1 049 |
| The Big Four | 1 362 | 746 | -616 |

Samtliga åtta Blogger-original finns i den lokala exportmappen `vault_originaltexter`. Ingen av dessa åtta Markdown-filer innehåller inbäddade bild- eller länkreferenser. Det utesluter inte att bilder har funnits i andra äldre webbversioner.

## Vad jämförelsen visar

- **Filmtips till Halloween:** Den nuvarande sidan är mycket kortare än Blogger-originalet. Den äldre HTML-backupen som kontrollerats har samma korta innehåll som den nuvarande sidan.
- **Dokumentärfilm:** Den nuvarande sidan saknar stora delar av Blogger-originalet. Den äldre HTML-backupen är inte en alternativ kopia av samma text: den innehåller en annan, längre dokumentärfilmstext med annan disposition och annat innehåll. Den får inte användas som ersättare för Blogger-originalet utan separat redaktionellt beslut.
- **Exploitation:** Blogger-originalet är cirka 1 049 ord längre än den nuvarande sidan. Den äldre HTML-backupen har i stort sett samma kortare text som den nuvarande sidan.
- **Riktigt otäcka filmer:** Blogger-originalet är cirka 614 ord längre. Den äldre HTML-backupen har i stort sett samma kortare text som den nuvarande sidan.
- **The Big Four:** Blogger-originalet är cirka 616 ord längre än nuvarande HTML.
- **Människans gryning:** Blogger-originalet är cirka 105 ord längre. Jämförelsen visar bland annat saknade avslutande avsnitt.
- **Vampyrer:** Blogger-originalet är cirka 70 ord längre. Den tydligaste skillnaden finns mot slutet av texten.
- **Sex lögner om videovåld:** Blogger-originalet är cirka 51 ord längre. En del av avvikelsen gäller en hänvisning till en teaserposter; kontrollera om bildmaterial saknas i den nuvarande sidan.

## Versionsrisker

- En äldre backup ska inte automatiskt betraktas som mer komplett eller mer korrekt än den nuvarande sidan.
- Dokumentärfilm är en tydlig versionskonflikt: den äldre HTML-backupen och Blogger-originalet är olika texter.
- Exploitation har tidigare även identifierats i ett separat Word-underlag med en annan omfattning. Det behöver jämföras innan en enda version utses till kanonisk.
- Mondo Movie Madness – varför tittar vi? saknar en motsvarande fristående fil i den aktuella Blogger-Markdown-exporten. En äldre fullständig text finns i en samlings-HTML och behöver extraheras och jämföras separat.

## Generator och test

Aktuell `main/index.py` prioriterar filer i `articles/` framför `Manus/Artiklar`. En ny textfil i `articles/` kan därför ersätta en befintlig artikel med samma normaliserade titel vid nästa generering.

Den aktuella parsern:
- känner igen `Titel:` och skapar en artikelpost,
- gör varje icke-tom källrad till ett stycke,
- hanterar Markdown-rubriker och enkel fet/kursiv formatering via `rad_till_paragraf`.

Ett lokalt parser-smoketest med de åtta exporterade textfilerna gav en artikelpost per fil och följande antal icke-tomma stycken: Dokumentärfilm 21, Exploitation 46, Filmtips 76, Människans gryning 21, Riktigt otäcka filmer 30, Sex lögner 14, The Big Four 24 och Vampyrer 24. Testet använde den äldre lokala projektkopian för parseranrop; det är inte ett fullständigt bygge med aktuell `main`.

## Återställningsstatus

- `articles/Filmtips till Halloween.txt` finns i återställningsgrenen och har nu titelraden normaliserad till exakt Blogger-titel.
- Övriga sju Blogger-original har jämförts, men har inte skrivits över i `articles/` ännu.
- Åtta äldre HTML-filer hade tillfälligt kopierats till `recovery_sources/candidates/` för jämförelse. De är duplicerade kopior av befintliga GitHub-backuper och behövs inte som extra filer; originalbackuperna på `main` lämnas orörda.
- Ingen publicerad HTML-sida har ändrats.
- Ingen ändring har gjorts i `main` eller i Vercels produktionsmiljö.

## Nästa säkra arbetsordning

1. Bygg en fullständig jämförelse för varje artikel, inklusive styckeordning och saknade avsnitt.
2. Avgör versionskonflikter, särskilt Dokumentärfilm och Exploitation.
3. Lägg endast verifierade Blogger-original i `articles/` som separata källfiler.
4. Kör generatorn isolerat från produktion och kontrollera HTML, navigation, kategorilistor och sökindex.
5. Gör en enda samlad förhandsgranskning när en hel grupp artiklar är färdig.
6. Öppna en draft-PR för granskning. Slå inte ihop till `main` utan uttryckligt godkännande.
