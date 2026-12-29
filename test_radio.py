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
