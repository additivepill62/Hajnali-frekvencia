import json
from datetime import datetime, timedelta, timezone

import pytest

import radio

MOST = datetime(2026, 12, 28, 4, 17, tzinfo=radio.IDOZONA)
CFG = json.loads((radio.GYOKER / "config.json").read_text("utf-8"))


def rss(*elemek):
    sorok = "".join(
        f"<item><title>{c}</title><link>{l}</link><description>&lt;p&gt;Leírás&lt;/p&gt;</description>"
        f"<pubDate>{m.astimezone(timezone.utc):%a, %d %b %Y %H:%M:%S} GMT</pubDate></item>"
        for c, l, m in elemek)
    return f'<rss version="2.0"><channel>{sorok}</channel></rss>'.encode()


HIREK = [{"id": 1, "kategoria": "belfold", "cim": "A", "leiras": "", "link": "https://x", "forras": "x"},
         {"id": 2, "kategoria": "tech", "cim": "B", "leiras": "", "link": "https://y", "forras": "y"}]


@pytest.mark.parametrize("link,kat", [
    ("https://telex.hu/belfold/2026/12/27/a", "belfold"),
    ("https://hvg.hu/itthon/20261228_a", "belfold"),
    ("https://hvg.hu/vilag/20261228_a", "kulfold"),
    ("https://telex.hu/techtud/2026/12/27/a", "tech"),
    ("https://hvg.hu/tudomany/20261228_a", "tech"),
    ("https://telex.hu/g7/penz/2026/12/27/a", "finance"),
    ("https://telex.hu/tamogatott-tartalom/2026/12/27/a", None),
    ("https://telex.hu/gasztro/2026/12/27/a", None)])
def test_kategoria(link, kat):
    assert radio.kategoria(link) == kat


def test_feed_szures():
    adat = rss(("Friss", "https://telex.hu/belfold/1", MOST - timedelta(hours=2)),
               ("Régi", "https://telex.hu/belfold/2", MOST - timedelta(hours=30)),
               ("Sport", "https://telex.hu/sport/3", MOST - timedelta(hours=1)))
    hirek = radio.feed_hirei(adat, MOST)
    assert [h["cim"] for h in hirek] == ["Friss"]
    assert hirek[0]["leiras"] == "Leírás"


def test_kiesett_forras_nem_allitja_meg(monkeypatch):
    def letolt(url):
        if "telex" in url:
            raise OSError("nincs net")
        return rss(("Hír", "https://hvg.hu/vilag/1", MOST))
    monkeypatch.setattr(radio, "letolt", letolt)
    assert len(radio.hirek_gyujtese(CFG, MOST)) == 1


def valasz(*sz):
    return "Tessék:\n" + json.dumps({"szakaszok": list(sz)}) + "\nChanges +0 -0"


def test_ai_valasz_sorrend_es_ellenorzes():
    ki = radio.szakaszok_kiolvasasa(valasz(
        {"tipus": "tech", "szoveg": "T", "forrasok": [2, 99]},
        {"tipus": "nyito", "szoveg": "N", "forrasok": []},
        {"tipus": "kulfold", "szoveg": "kitalált", "forrasok": [77]}), HIREK)
    assert [s["tipus"] for s in ki] == ["nyito", "tech"]
    assert ki[1]["forrasok"] == [2]


@pytest.mark.parametrize("rossz", ["", "Sajnos nem megy.", '{"szakaszok": [{"tipus"',
                                   valasz({"tipus": "nyito", "szoveg": "N"})])
def test_rossz_valasznal_tartalek(monkeypatch, rossz):
    monkeypatch.delenv("LLM_URL", raising=False)
    monkeypatch.setattr(radio, "copilot", lambda p, c: rossz)
    szakaszok, szerzo = radio.szoveg_irasa(CFG, HIREK, None, MOST)
    assert szerzo == "tartalek"
    assert [s["tipus"] for s in szakaszok] == ["nyito", "belfold", "tech", "zaro"]


# ---------- Archívum ----------

MA = MOST.date()


def elo_oldal(monkeypatch, korok, hiba=None):
    """Hamis élő oldal, amin a megadott napokkal korábbi adások vannak hanggal."""
    fajlok = {"lista.json": json.dumps(
        [{"datum": str(MA - timedelta(days=k)), "hossz": 180, "hang": True} for k in korok]).encode()}
    for k in korok:
        fajlok[f"{MA - timedelta(days=k)}.txt"] = b"szoveg"
        fajlok[f"{MA - timedelta(days=k)}.mp3"] = b"hang"

    def letolt(url):
        nev = url.split("/archiv/")[1].split("?")[0]
        if hiba or nev not in fajlok:
            raise radio.urllib.error.HTTPError(url, hiba or 404, "", {}, None)
        return fajlok[nev]
    monkeypatch.setattr(radio, "letolt", letolt)
    monkeypatch.setattr(radio.time, "sleep", lambda mp: None)


def test_lejart_adasok_eltunnek(monkeypatch, tmp_path):
    elo_oldal(monkeypatch, [0, 1, 6, 7, 13, 14, 30])
    lista = radio.archivum_athozasa("https://a/", tmp_path, MA)
    assert [((MA - radio.date.fromisoformat(a["datum"])).days, a["hang"]) for a in lista] == [
        (1, True), (6, True), (7, False), (13, False)]
    assert len(list(tmp_path.glob("*.mp3"))) == 2
    assert len(list(tmp_path.glob("*.txt"))) == 4


def test_elso_futaskor_ures(monkeypatch, tmp_path):
    monkeypatch.setattr(radio, "letolt", lambda url: (_ for _ in ()).throw(
        radio.urllib.error.HTTPError(url, 404, "", {}, None)))
    assert radio.archivum_athozasa("https://a/", tmp_path, MA) == []


def test_szerverhibanal_megall_es_nem_torli_az_archivumot(monkeypatch, tmp_path):
    elo_oldal(monkeypatch, [1], hiba=503)
    with pytest.raises(radio.urllib.error.HTTPError):
        radio.archivum_athozasa("https://a/", tmp_path, MA)


@pytest.mark.parametrize("repo,cim", [("Dani/Radio", "https://dani.github.io/Radio/"),
                                      ("Dani/dani.github.io", "https://dani.github.io/")])
def test_oldal_cime(monkeypatch, repo, cim):
    monkeypatch.setenv("GITHUB_REPOSITORY", repo)
    assert radio.oldal_cime() == cim
