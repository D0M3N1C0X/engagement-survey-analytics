# Disegno di valutazione delle azioni

I team scelti per un punteggio basso migliorano alla survey successiva anche senza fare nulla: una parte del
punteggio basso era sfortuna, e la sfortuna non si ripete. Un confronto prima-dopo attribuisce questo rimbalzo al
piano. Nell'esempio a due rilevazioni del report il prima-dopo indicava +9 punti, ma i team in attesa
erano saliti di 2 da soli. L'unica difesa è un gruppo di confronto di team ammissibili che non hanno ancora iniziato. Questo modulo decide
quali sono, **prima** che parta qualsiasi piano.

## 1. Quali piani si valutano

| | |
|---|---|
| Piano | [es. coaching sul supporto del responsabile] |
| Esito che dovrebbe muovere | [dimensione, % favorevoli] ed engagement |
| Team ammissibili | [regola, es. terzo inferiore su Manager Support, almeno 5 rispondenti] |
| Numero di ammissibili | [n] |

## 2. L'estrazione

I team ammissibili si elencano in un ordine fisso (codice team), poi si dividono a sorte: metà parte subito, metà
dopo la survey successiva. Tutti ricevono il piano; l'estrazione decide solo quando.

| | |
|---|---|
| Metodo | [generatore casuale con seme [n] / estrazione in busta chiusa] |
| Eseguita da, alla presenza di | [nome], [nome] |
| Data | [data] |
| Partono subito | [elenco o file] |
| Partono dopo la prossima survey | [elenco o file] |

Perché a sorte: se scelgono i responsabili, partono per primi i più motivati, e i loro team sarebbero migliorati
comunque.

## 3. Che cosa si confronta

Alla survey successiva, per i team con almeno 5 rispondenti in entrambe le rilevazioni:

    effetto = (variazione nei team con il piano) − (variazione nei team in attesa)

con un intervallo ottenuto ricampionando i team, come nella sezione 5 del report. Si riportano accanto i tassi di
risposta dei due gruppi: se in uno dei due il tasso è calato, il confronto è più debole.

## 4. Quanto grande deve essere la differenza per vederla?

Con 20-25 team per parte, l'esempio del report aveva un intervallo di circa ±6 punti attorno alla stima. Un piano
che dovrebbe muovere una dimensione di 2-3 punti non si distinguerà da nessun effetto con questi numeri: aggregare
più team o attendere due rilevazioni.

| Team per parte | Effetto atteso | Si può vedere? |
|---|---|---|
| [n] | [punti] | [sì / solo se grande / no: aggregare o estendere] |

## 5. Regola di decisione, scritta ora

| Risultato | Decisione |
|---|---|
| Effetto positivo, intervallo sopra lo zero | Estendere; i team in attesa partono |
| L'intervallo include lo zero | I team in attesa partono comunque (era stato promesso); non dire che il piano funziona; ridisegnarlo prima di estenderlo altrove |
| Il tasso di risposta è crollato in un gruppo | Non leggere il risultato |

## Firme

| Ruolo | Nome | Data |
|---|---|---|
| People analytics | | |
| Direttore HR | | |
