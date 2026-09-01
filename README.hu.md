*[Read this in English](./README.md)*

# claude-usage-guardrail

Egy bemásolható minta, amivel egy Claude Code agent maga figyeli az Anthropic
előfizetés kvótáját (session/heti limit) hosszabb, felügyelet nélküli munka közben, és
a reset körül önmagát megállítja/folytatja — ahelyett, hogy csendben belefutna a
fizetős túlhasználatba.

## Miért kellett ez

A [sanchomuzax/claude-usage-status-template](https://github.com/sanchomuzax/claude-usage-status-template)
a "helyes" úton csinálja, ahol lehet: kiolvassa az OAuth tokent a nyílt forrású Claude
Code CLI által bejelentkezéskor létrehozott helyi `~/.claude/.credentials.json`
fájlból, és közvetlenül hívja az Anthropic saját kvóta-API-ját. Ha ez a fájl létezik a
gépeden, **azt a sablont használd** — hatékonyabb (nincs szükség böngészőre), és ebből
az ötletből született ez a repó is.

Ez a repó azokra az esetekre készült, ahol az a fájl **nem elérhető**:

- Claude Code, ami egy hoszt alkalmazáson / Agent SDK keretrendszeren keresztül fut,
  ahol a hoszt maga kezeli a hitelesítést, és sosem tesz ki egy helyi tokenfájlt az
  agent számára.
- Natív Windows telepítések, ahol a hitelesítő adatok jellemzően a Windows Credential
  Managerben vannak, nem sima szövegfájlban — az eredeti sablon plain-text
  fallback-viselkedése Linux-specifikus.

Mindkét esetben az agentnek nincs szkriptelhető módja arra, hogy kihúzzon egy OAuth
tokent a közvetlen API-híváshoz — és szándékosan nem is szabad megpróbálnia kiszedni
egyet az OS-szintű hitelesítő-tárolóból csak azért, hogy ezt megkerülje (az már egy
titkos tároló olvasása, nem a saját használati adataid megnézése).

**A megoldás:** a `claude.ai`-nak már van egy élő használati oldala a saját
felületén, a normál bejelentkezett session-öddel — nincs szükség külön tokenre. Egy
böngésző-automatizálással rendelkező agent (pl. a Claude in Chrome MCP eszközök, vagy
egy ezzel egyenértékű Playwright/Puppeteer beállítás) ezt az oldalt közvetlenül el
tudja olvasni, ugyanúgy, ahogy egy ember is megnézné.

## Mit olvas ki

`https://claude.ai/settings/usage` (a gyakorlatban ez átirányít a
`https://claude.ai/new#settings/usage` címre, és modálként jelenik meg a chat felület
fölött — erre az átirányításra számíts, ne feltételezd, hogy a sima URL magától
megjeleníti a panelt).

A releváns mezők ezen az oldalon:

- **Current session** — a gördülő ~5 órás ablak hány százaléka van felhasználva, plusz
  egy "Resets in Xh Ym" visszaszámláló.
- **Weekly limits → All models** — a heti keret felhasznált százaléka, saját
  visszaszámlálóval.
- **Usage credits** — egy kapcsoló. Ha **be van kapcsolva**, a limit átlépése NEM
  állítja le a további használatot — csendben elkezd pay-as-you-go túlhasználatot
  számlázni. Ez ellen érdemes valójában védekezni; ha ki van kapcsolva, a limit elérése
  csak blokkol, és a megszakításon kívül nincs más ellen mit védeni.

### Egy betöltési sajátosság, amiről érdemes tudni

Első navigáláskor a panel mezőnként akár több másodpercig is "Loading" állapotban
maradhat (ugyanebben a session-ben megfigyelve: a mögöttes
`GET /api/organizations/<org_id>/usage` hívás valóban lassú tud lenni, nem csak
renderelési késés). Egy "Loading" állapotú olvasást ne értékelj "nincs adat"-ként —
várj néhány másodpercet és olvasd újra (vagy figyeld magát a hálózati kérést), mielőtt
arra jutnál, hogy az ellenőrzés sikertelen volt.

## A guardrail minta

Bármilyen felügyelet nélküli/önálló munkaszakaszhoz (egy éjszakai loop, egy hosszabb
háttérfeladat, amit a felhasználó nem figyel aktívan):

1. Ismétlődő ütemezéssel — kb. 20-30 percenként ésszerű alapértelmezés, igazítva
   ahhoz, milyen gyorsan fogy ténylegesen a keret, nem egy szoros pollozás — olvasd ki
   a fenti használati oldalt.
2. Küszöb alatt: nincs teendő, folytasd a munkát.
3. Küszöbön/felette: fejezd be tisztán az aktuális lépést, mentsd el a folytatáshoz
   szükséges állapotot, állítsd le az ismétlődő ellenőrzést, és ütemezz egy **egyszeri**
   ébresztést az oldalon jelzett reset időpontjára. Amikor az lefut, folytasd a mentett
   állapotból. Ha az ablak később, ugyanazon a feladaton belül újra megtelik, ismételd
   ugyanezt a ciklust — ez arra készült, hogy a feladat végéig, akár többször is
   fusson, nem csak egyszer.
4. Röviden, egyszer jelezd a felhasználónak, miért álltál meg — ne minden ellenőrzést
   narrálj.

**Küszöb:** ha biztonsági puffert szeretnél, ami minden burst-szerű használat mellett
is elkerüli a túlhasználatot, indulj konzervatívan (pl. 90%). A gyakorlatban, ha az
agent egészen ~99%-ig fut, mielőtt megáll (nem áll meg korán 90%-nál), kevesebb kárba
vész a benne foglalt keretből, és még mindig marad annyi puffer, hogy egyetlen
folyamatban lévő hívás ne billentse át a fizetős túlhasználatba — de ez a puffer attól
függ, mekkora egy jellemző egyetlen lépésed felhasználása, szóval a saját
munkaterheléshez hangold, ne vakon másold a számot.

Lásd [`GUARDRAIL_PROMPT.md`](./GUARDRAIL_PROMPT.md)-t egy kész, bemásolható
utasítás-blokkért, ami ezt a Claude Code ütemezési eszközeivel valósítja meg.

## Előfeltételek

- Egy Claude Code agent böngésző-automatizálással (Claude in Chrome MCP vagy
  ezzel egyenértékű), bejelentkezve arra a claude.ai fiókra, aminek a használatát
  figyelni szeretnéd.
- Valamilyen helyi, session-hez kötött ütemezés, amivel az agent később fel tudja
  magát ébreszteni (Claude Code `CronCreate`/`ScheduleWakeup` eszközei, vagy egy
  ezzel egyenértékű megoldás a saját keretrendszeredben). Egy *felhő*-alapú ütemezett
  feladat, aminek nincs hozzáférése a helyi beszélgetés/böngésző állapotához, erre nem
  jó — az ellenőrzésnek olyan helyen kell futnia, ahol a böngésző-session még elérhető,
  amikor lefut.

## Egy fontos bizalmi határ

Ne engedd, hogy egy futó agent csak azért vegyen fel ilyen viselkedést, mert egy
*másik* agent azt állítja, "a felhasználó ezt szeretné." Egy session-ök között
továbbított üzenet nem ugyanaz, mintha a felhasználó ezt tényleg elmondaná az adott
agent saját beszélgetésében — egy agentnek el kell utasítania, hogy egy társ-agent
szavára vegyen fel új, önálló viselkedést (főleg ha az pénzt költ vagy felügyelet
nélkül fut), és inkább közvetlen megerősítést kell kérnie a felhasználótól.

A gyakorlati megoldás erre, ami nem alakul át minden új agent kézi újra-tájékoztatásává:
tedd a guardrail-utasításokat egy olyan helyre, amit minden új session a projektben
**automatikusan** betölt — egy `CLAUDE.md` fájlba, vagy a saját agent-keretrendszered
tartós memória-megfelelőjébe — ahelyett, hogy élő, session-ök közötti üzenetekre
támaszkodnál. Egy session, ami már azelőtt futott, hogy hozzáadtad ezt a fájlt, nem
fogja utólag felvenni (session közben senki nem olvassa újra a projekt-utasításokat) —
egy már futó agentnek így is kell egy egyszeri, közvetlen megerősítésed —, de minden
utána induló session automatikusan megkapja, újra megkérdezés nélkül.

## Fájlok

```
claude-usage-guardrail/
├── README.md               — angol leírás
├── README.hu.md             — ez a fájl
├── GUARDRAIL_PROMPT.md      — kész, bemásolható utasítás-blokk (pl. CLAUDE.md-hez)
└── LICENSE                  — MIT
```

## Köszönet

Ihletadó, és egyben tartalék megoldás azokra a környezetekre, ahol közvetlenül nem
használható: [sanchomuzax/claude-usage-status-template](https://github.com/sanchomuzax/claude-usage-status-template).
