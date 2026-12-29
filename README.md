# Hajnali Frekvencia

Hajnalonta magától elkészülő, 3 perces rádióadás: időjárás, belföld, külföld, tech, finance.

    GitHub Actions (hajnalban) → RSS + Open-Meteo → AI szöveg → TTS + zene → GitHub Pages → telefon

## Beüzemelés

1. **Repo:** hozz létre egy *publikus* repót, és töltsd fel ide a mappa tartalmát. A `.github` mappa is kell.
2. **Token:** GitHub → Settings → Developer settings → Fine-grained tokens → új token.
   A saját fiókod legyen a tulajdonos, és csak a **Copilot Requests** jogot add meg neki.
3. **Titok:** a repóban Settings → Secrets and variables → Actions → New repository secret.
   Név: `COPILOT_TOKEN`, érték: a token. Sehova máshova ne írd be.
4. **Pages:** a repóban Settings → Pages → Source: **GitHub Actions**.
5. **Próba:** Actions → Reggeli adás → Run workflow. A végén ott a weboldal linkje.
6. **Telefon:** nyisd meg Chrome-ban, majd menü → Hozzáadás a kezdőképernyőhöz.

## Mennyi kreditet eszik?

A próba előtt és után nézd meg a Copilot-fogyasztásodat a GitHub Billing oldalán.
Havi 200 kredittel napi 6 alatt fér bele. Ha több, válts API-ra:
`LLM_URL` és `LLM_MODEL` a repo *Variables*, `LLM_KEY` a *Secrets* közé
(bármely OpenAI-kompatibilis szolgáltató jó).

## Ha valami elromlik

| Mi történt | Mi lesz |
|---|---|
| Az AI nem válaszol, vagy elfogyott a kredit | Tartalék adás: időjárás + hírcímek |
| Az egyik hírforrás kiesik | A másikból készül adás |
| Nincs hír, vagy a hang nem készül el | A legutóbbi adás marad kint, az oldal kiírja, hogy régi |
| 60 napig nem nyúlsz a repóhoz | A GitHub leállítja az időzítést, az Actions fülön egy gomb visszakapcsolja |

Az `edge-tts` nem hivatalos kliens a Microsoft hangjaihoz, ezért bármikor eltörhet.
Olyankor a `felolvas()` függvényt kell másik TTS-re cserélni.

## Archívum

Az oldal alján minden adás letölthető: a hang 7, a szöveg 14 napig. A törlés a napi futáskor történik.
Naponta egy adás marad meg, egy aznapi újrafuttatás felülírja az aznapit.
Az időket a `radio.py` elején a `HANG_NAPOK` és a `SZOVEG_NAPOK` állítja.

## Testreszabás

`config.json`: város, DJ neve, hang (`hu-HU-NoemiNeural` a női), hírforrások.
A DJ stílusa a `radio.py` `prompt()` függvényében van. Az alázene a `hang/alazene.mp3`, saját fájlra cserélhető.

Helyi futtatás: `pip install -r requirements.txt`, kell még `ffmpeg` és a Copilot CLI, majd `python radio.py`.
Tesztek: `pytest`.
