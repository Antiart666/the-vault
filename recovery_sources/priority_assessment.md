# Prioriterad återställningskontroll

Detta är en kontrollista, inte en instruktion att automatiskt skriva över publicerade sidor. Ordräkning är en varningssignal; varje version måste jämföras stycke för stycke innan en källa väljs.

## Stora avvikelser i Blogger-exporten

Jämförelsen nedan använder den separata Blogger-Markdown-exporten och den publicerade HTML-versionen som fanns i den uppladdade projektkopian. Ordräkningarna är ungefärliga och kan påverkas av rubriker, listor och HTML-format.

| Artikel | Blogger-export | HTML i projektkopian | Skillnad |
|---|---:|---:|---:|
| Filmtips till Halloween | ca 500 | ca 54 | ca 446 färre |
| Dokumentärfilm | ca 1 517 | ca 599 | ca 918 färre |
| Exploitation | ca 2 467 | ca 1 425 | ca 1 042 färre |
| Riktigt otäcka filmer | ca 2 952 | ca 2 345 | ca 607 färre |

## Ytterligare kontroller från tidigare GitHub-läsning

- The Big Four: publicerad version ca 757 ord; Blogger-export ca 1 375 ord. Kontrollera fullständig text och eventuella tillägg innan återställning.
- Vampyrer: publicerad version ca 1 561 ord; Blogger-export ca 1 643 ord. Mindre avvikelse, men kontrollera att stycken och slut inte saknas.
- Människans gryning: publicerad version ca 514 ord; Blogger-export ca 628 ord.
- Sex lögner om videovåld: publicerad version ca 695 ord; Blogger-export ca 749 ord.

## Källkonflikter – får inte lösas automatiskt

- Dokumentärfilm har minst tre versioner: publicerad sida ca 599 ord, Blogger-export ca 1 517 ord och en äldre HTML-backup ca 2 154 ord. Den längre backupen kan vara en annan eller utökad version. Ingen version ska väljas utan innehållsjämförelse.
- Exploitation har en längre Blogger-export (ca 2 467 ord), medan ett separat Word-underlag tidigare kontrollerats till ca 1 409 ord. Det kan vara olika versioner eller omfattning.
- Riktigt otäcka filmer har även en äldre HTML-kopia med annan ordmängd än Blogger-exporten. Kontrollera textens början, slut och styckeordning.
- Mondo Movie Madness – varför tittar vi? Den nuvarande sidan är mycket kortare än en äldre fullständig artikel som finns inbäddad i en äldre samlings-HTML. Den behöver extraheras och jämföras separat; den finns inte som egen fil i den aktuella Blogger-Markdown-exporten.

## Rekommenderad arbetsordning

1. Filmtips till Halloween – stor och tydlig avvikelse samt en egen Blogger-källa.
2. Dokumentärfilm – stor avvikelse, men först versionsjämförelse mellan tre källor.
3. Exploitation – stor avvikelse och motstridiga Word/Blogger-underlag.
4. Riktigt otäcka filmer – stor avvikelse och flera äldre versioner.
5. The Big Four och Människans gryning – jämför originaltexten stycke för stycke.
6. Vampyrer och Sex lögner – kontrollera avslut, rubriker och mindre textskillnader.
7. Mondo Movie Madness – extrahera den äldre fullständiga artikeln och fastställ rätt källa.

## Skydd

Inga av dessa artiklar har skrivits över i `main`. Den här grenen innehåller endast återställningsdokumentation. Originalmaterial ska läggas in som separata källfiler först efter verifiering och därefter testas genom generatorn.