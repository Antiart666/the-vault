# Prioriterad återställningskontroll – uppdaterad 2026-12-20

Jämförelsen omfattar åtta Blogger-original i Markdown-arkivet, nuvarande HTML-sidor i GitHub `main` och äldre arkivversioner. Ordräkningen är ungefärlig och gjord med samma tokeniseringsmetod där jämförelserna utförts. Olika verktyg kan skilja några ord.

## Jämförelse

| Artikel | Blogger-original | Nuvarande HTML | Äldre arkivversion |
|---|---:|---:|---:|
| Sex lögner om videovåld | 739 | 692 | 735 |
| Människans gryning | 612 | 516 | 629 |
| Vampyrer | 1 636 | 1 567 | 1 672 |
| Riktigt otäcka filmer | 2 952 | 2 341 | 2 706 |
| Dokumentärfilm | 1 517 | 592 | 1 503 |
| Filmtips till Halloween | 498 | 53 | 392 |
| Exploitation | 2 467 | 1 422 | 1 422 |
| The Big Four | 1 362 | 754 | 1 348 |

De äldre arkivversionerna finns på olika platser. Framför allt ligger flera av de äldre bloggtexterna samlade i `komedier_artiklar_om_film.html`; Filmtips till Halloween finns även i `statistik_och_lärdomar.html`. En ensam backup med samma titel är inte alltid rätt version.

## Viktiga slutsatser

- **Dokumentärfilm:** Den nuvarande sidan är cirka 925 ord kortare än Blogger-originalet. En äldre version i `komedier_artiklar_om_film.html` är cirka 1 503 ord och ligger nära Blogger-originalets 1 517 ord. Den är en relevant jämförelsekälla, men innehåller vissa textförändringar och ska inte ersätta Blogger-originalet utan styckevis kontroll. En annan fristående fil med rubriken Dokumentärfilm innehåller en annan text och är inte samma artikel.
- **The Big Four:** Den nuvarande sidan är cirka 608 ord kortare. Den äldre versionen i `komedier_artiklar_om_film.html` är cirka 1 348 ord och ligger nära Blogger-originalets 1 362 ord.
- **Filmtips till Halloween:** Den nuvarande sidan är mycket kortare. En äldre version i `statistik_och_lärdomar.html` är cirka 392 ord, alltså betydligt mer än dagens 53 men fortfarande kortare än Blogger-originalet på cirka 498 ord. En annan äldre samlingssida innehåller en ännu kortare version.
- **Riktigt otäcka filmer:** Den äldre samlingsversionen är cirka 2 706 ord, längre än nuvarande HTML men fortfarande cirka 246 ord kortare än Blogger-originalet.
- **Människans gryning:** Den äldre samlingsversionen är cirka 629 ord och ligger nära Blogger-originalet. Den nuvarande sidan är kortare.
- **Vampyrer:** Den äldre samlingsversionen är cirka 1 672 ord, nära Blogger-originalet. Den nuvarande sidan saknar bland annat avslutande text.
- **Sex lögner om videovåld:** Den äldre samlingsversionen är cirka 735 ord, mycket nära Blogger-originalet på 739 ord. Den nuvarande sidan är kortare och saknar bland annat en textdel kopplad till en teaserposter.
- **Exploitation:** Blogger-originalet är cirka 1 045 ord längre än både nuvarande HTML och den äldre fristående kopia som kontrollerats. Ett separat Word-underlag har också identifierats med annan omfattning; versionsval kräver jämförelse.

## Källrisker

- Äldre HTML-samlingar har på vissa ställen förändrade ord, bland annat ersättningar som `una` och `many`. De ska betraktas som jämförelsekällor, inte som automatiskt korrekta original.
- Ordräkning visar var vi ska titta, men avgör inte vilken textversion som är rätt.
- Mondo Movie Madness – varför tittar vi? saknar motsvarande fristående fil i den aktuella Blogger-Markdown-exporten. En äldre fullständig text finns i en samlings-HTML och behöver extraheras och jämföras separat.

## Generator och test

Aktuell `main/index.py` prioriterar filer i `articles/` framför `Manus/Artiklar`. En ny textfil i `articles/` kan därför ersätta en befintlig artikel med samma normaliserade titel vid nästa generering.

Den aktuella parsern:
- känner igen `Titel:` och skapar en artikelpost,
- gör varje icke-tom källrad till ett stycke,
- hanterar Markdown-rubriker och enkel fet/kursiv formatering via `rad_till_paragraf`.

Ett lokalt parser-smoketest med åtta exporterade textfiler gav en artikelpost per fil och följande antal icke-tomma stycken: Dokumentärfilm 21, Exploitation 46, Filmtips 76, Människans gryning 21, Riktigt otäcka filmer 30, Sex lögner 14, The Big Four 24 och Vampyrer 24. Testet använde den äldre lokala projektkopian för parseranrop; det är inte ett fullständigt bygge med aktuell `main`.

## Återställningsstatus

- `articles/Filmtips till Halloween.txt` finns i återställningsgrenen och titelraden matchar nu Blogger-originalet exakt.
- Övriga sju Blogger-original har jämförts, men har inte skrivits över i `articles/` ännu.
- Tillfälliga kopior av äldre HTML-filer har tagits bort från återställningsgrenen eftersom originalbackuperna redan finns kvar på `main`.
- Ingen publicerad HTML-sida har ändrats.
- Ingen ändring har gjorts i `main` eller i Vercels produktionsmiljö.

## Nästa säkra arbetsordning

1. Jämför varje artikel stycke för stycke och fastställ vilken källa som är bäst.
2. Avgör versionskonflikter, särskilt Exploitation.
3. Lägg endast verifierade Blogger-original i `articles/` som separata källfiler.
4. Kör generatorn isolerat från produktion och kontrollera HTML, navigation, kategorilistor och sökindex.
5. Gör en enda samlad förhandsgranskning när en hel grupp artiklar är färdig.
6. Öppna en draft-PR för granskning. Slå inte ihop till `main` utan uttryckligt godkännande.
